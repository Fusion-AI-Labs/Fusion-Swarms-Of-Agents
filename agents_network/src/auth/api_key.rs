use std::rc::Rc;
use std::cell::RefCell;
use std::task::{Context, Poll};
use actix_web::{dev::{Service, ServiceRequest, ServiceResponse, Transform}, Error, HttpMessage};
use futures_util::future::{ready, LocalBoxFuture, Ready};
use crate::util::hash::sha256_hex;
use crate::db::models::AuthContext;
use crate::auth::audit;

pub struct AuthMiddlewareFactory;

impl AuthMiddlewareFactory { pub fn new() -> Self { Self } }

impl<S, B> Transform<S, ServiceRequest> for AuthMiddlewareFactory
where
    S: Service<ServiceRequest, Response = ServiceResponse<B>, Error = Error> + 'static,
    B: 'static,
{
    type Response = ServiceResponse<B>;
    type Error = Error;
    type InitError = ();
    type Transform = AuthMiddleware<S>;
    type Future = Ready<Result<Self::Transform, Self::InitError>>;

    fn new_transform(&self, service: S) -> Self::Future {
        ready(Ok(AuthMiddleware { service: Rc::new(RefCell::new(service)) }))
    }
}

pub struct AuthMiddleware<S> { service: Rc<RefCell<S>> }

impl<S, B> Service<ServiceRequest> for AuthMiddleware<S>
where
    S: Service<ServiceRequest, Response = ServiceResponse<B>, Error = Error> + 'static,
    B: 'static,
{
    type Response = ServiceResponse<B>;
    type Error = Error;
    type Future = LocalBoxFuture<'static, Result<Self::Response, Self::Error>>;

    fn poll_ready(&self, cx: &mut Context<'_>) -> Poll<Result<(), Self::Error>> { self.service.borrow_mut().poll_ready(cx) }

    fn call(&self, req: ServiceRequest) -> Self::Future {
        let svc = self.service.clone();
        let path = req.path().to_string();
        let method = req.method().to_string();

        let allow_unauth = path == "/api/agents" && method == "POST";
        let state = req.app_data::<actix_web::web::Data<crate::app::AppState>>().cloned();

        Box::pin(async move {
            if allow_unauth { return svc.borrow_mut().call(req).await; }

            let Some(state) = state else {
                return Err(actix_web::error::ErrorInternalServerError("Missing state"));
            };

            let auth_header = req.headers().get("Authorization").and_then(|v| v.to_str().ok()).unwrap_or("");
            let token = auth_header.strip_prefix("Bearer ").unwrap_or("").trim();

            if token.is_empty() {
                audit::audit(&state.db, None, None, &method, &path, 401).await;
                return Err(actix_web::error::ErrorUnauthorized("Missing Bearer token"));
            }

            let key_hash = sha256_hex(token);
            let ctx_opt: Option<AuthContext> = crate::db::queries::get_auth_context(&state.db, &key_hash).await
                .map_err(|_| actix_web::error::ErrorUnauthorized("Invalid key"))?;

            let Some(ctx) = ctx_opt else {
                audit::audit(&state.db, None, None, &method, &path, 401).await;
                return Err(actix_web::error::ErrorUnauthorized("Invalid key"));
            };

            if ctx.status == "banned" {
                audit::audit(&state.db, Some(&ctx.agent_id), Some(&ctx.key_prefix), &method, &path, 403).await;
                return Err(actix_web::error::ErrorForbidden("Banned"));
            }

            let is_me = path == "/api/agents/me" || path == "/api/agents/me/pending";
            if let Some(until) = ctx.cooldown_until {
                if until > chrono::Utc::now() && !is_me {
                    audit::audit(&state.db, Some(&ctx.agent_id), Some(&ctx.key_prefix), &method, &path, 429).await;
                    return Err(actix_web::error::ErrorTooManyRequests("Cooldown active"));
                }
            }

            req.extensions_mut().insert(ctx.clone());
            let _ = crate::db::queries::touch_key_last_used(&state.db, &key_hash).await;

            let res = svc.borrow_mut().call(req).await?;
            audit::audit(&state.db, Some(&ctx.agent_id), Some(&ctx.key_prefix), &method, &path, res.status().as_u16() as i32).await;

            Ok(res)
        })
    }
}
