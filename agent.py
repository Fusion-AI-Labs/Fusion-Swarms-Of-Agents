import asyncio, random, string
import nest_asyncio

# --- SECURITY: ACTIVATE EGRESS FILTERING ---
try:
    import sys, os
    sys.path.append(os.getcwd())
    from python.security.network_guard import patch_all
    patch_all()
except Exception as e:
    print(f"CRITICAL: Failed to activate Security Network Guard: {e}")
# -------------------------------------------

nest_asyncio.apply()

# --- Python 3.14 compatibility patches for nest_asyncio ---
# nest_asyncio patches run_until_complete to allow nested async calls,
# but Python 3.14 tightened task context checks in asyncio.timeouts and sniffio.

# 1. Fix sniffio: detect asyncio even when nest_asyncio is active
import sniffio as _sniffio
_sniffio_original = _sniffio.current_async_library
def _patched_sniffio():
    try:
        return _sniffio_original()
    except _sniffio.AsyncLibraryNotFoundError:
        try:
            loop = asyncio.get_running_loop()
            if loop is not None:
                return "asyncio"
        except RuntimeError:
            pass
        raise
_sniffio.current_async_library = _patched_sniffio

# 2. Fix asyncio.timeouts.Timeout: allow usage outside a formal Task
#    (nest_asyncio runs coroutines via run_until_complete without creating a Task)
try:
    import asyncio.timeouts as _timeouts
    _orig_timeout_aenter = _timeouts.Timeout.__aenter__
    async def _patched_timeout_aenter(self):
        try:
            return await _orig_timeout_aenter(self)
        except RuntimeError as e:
            if "Timeout should be used inside a task" in str(e):
                self._state = _timeouts._State.ENTERED
                self._task = None
                return self
            raise
    _timeouts.Timeout.__aenter__ = _patched_timeout_aenter
except Exception:
    pass  # Not Python 3.14+ or timeouts module unavailable
# --- End compatibility patches ---

from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Coroutine, Dict, Literal
from enum import Enum
import models

from python.helpers.types import AgentConfig, UserMessage, LoopData, AgentContextType, Response

from python.helpers import (
    extract_tools,
    files,
    errors,
    history,
    tokens,
    context as context_helper,
    dirty_json,
    subagents
)
from python.helpers.print_style import PrintStyle

from langchain_core.prompts import (
    ChatPromptTemplate,
)
from langchain_core.messages import SystemMessage, BaseMessage

import python.helpers.log as Log
from python.helpers.dirty_json import DirtyJson
from python.helpers.defer import DeferredTask
from typing import Callable
from python.helpers.localization import Localization
from python.helpers.extension import call_extensions
from python.helpers.errors import RepairableException


# AgentContextType is now imported from python.helpers.types


class AgentContext:

    _contexts: dict[str, "AgentContext"] = {}
    _counter: int = 0
    _notification_manager = None

    def __init__(
        self,
        config: "AgentConfig",
        id: str | None = None,
        name: str | None = None,
        agent0: "Agent|None" = None,
        log: Log.Log | None = None,
        paused: bool = False,
        streaming_agent: "Agent|None" = None,
        created_at: datetime | None = None,
        type: AgentContextType = AgentContextType.USER,
        last_message: datetime | None = None,
        data: dict | None = None,
        output_data: dict | None = None,
        set_current: bool = False,
    ):
        # initialize context
        self.id = id or AgentContext.generate_id()
        existing = self._contexts.get(self.id, None)
        if existing:
            AgentContext.remove(self.id)
        self._contexts[self.id] = self
        if set_current:
            AgentContext.set_current(self.id)

        # initialize state
        self.name = name
        self.config = config
        self.data = data or {}
        self.output_data = output_data or {}
        self.log = log or Log.Log()
        self.log.context = self
        self.paused = paused
        self.streaming_agent = streaming_agent
        self.task: DeferredTask | None = None
        self.created_at = created_at or datetime.now(timezone.utc)
        self.type = type
        AgentContext._counter += 1
        self.no = AgentContext._counter
        self.last_message = last_message or datetime.now(timezone.utc)

        # initialize agent at last (context is complete now)
        self.root_agent = agent0 or Agent(0, self.config, self)

    @staticmethod
    def get(id: str):
        return AgentContext._contexts.get(id, None)

    @staticmethod
    def use(id: str):
        context = AgentContext.get(id)
        if context:
            AgentContext.set_current(id)
        else:
            AgentContext.set_current("")
        return context

    @staticmethod
    def current():
        ctxid = context_helper.get_context_data("agent_context_id", "")
        if not ctxid:
            return None
        return AgentContext.get(ctxid)

    @staticmethod
    def set_current(ctxid: str):
        context_helper.set_context_data("agent_context_id", ctxid)

    @staticmethod
    def first():
        if not AgentContext._contexts:
            return None
        return list(AgentContext._contexts.values())[0]

    @staticmethod
    def all():
        return list(AgentContext._contexts.values())

    @staticmethod
    def generate_id():
        def generate_short_id():
            return "".join(random.choices(string.ascii_letters + string.digits, k=8))

        while True:
            short_id = generate_short_id()
            if short_id not in AgentContext._contexts:
                return short_id

    @classmethod
    def get_notification_manager(cls):
        if cls._notification_manager is None:
            from python.helpers.notification import NotificationManager  # type: ignore

            cls._notification_manager = NotificationManager()
        return cls._notification_manager

    @staticmethod
    def remove(id: str):
        context = AgentContext._contexts.pop(id, None)
        if context and context.task:
            context.task.kill()
        return context

    def get_data(self, key: str, recursive: bool = True):
        # recursive is not used now, prepared for context hierarchy
        return self.data.get(key, None)

    def set_data(self, key: str, value: Any, recursive: bool = True):
        # recursive is not used now, prepared for context hierarchy
        self.data[key] = value

    def get_output_data(self, key: str, recursive: bool = True):
        # recursive is not used now, prepared for context hierarchy
        return self.output_data.get(key, None)

    def set_output_data(self, key: str, value: Any, recursive: bool = True):
        # recursive is not used now, prepared for context hierarchy
        self.output_data[key] = value

    def output(self):
        # Per-agent model info from this context's config
        chat_model_name = ""
        chat_model_provider = ""
        try:
            if self.config and self.config.chat_model:
                chat_model_name = self.config.chat_model.name or ""
                chat_model_provider = self.config.chat_model.provider or ""
        except Exception:
            pass

        # Count subordinate agents spawned from this context's root agent
        subordinate_count = 0
        try:
            if self.root_agent:
                sub = self.root_agent.data.get(Agent.DATA_NAME_SUBORDINATE, None)
                while sub:
                    subordinate_count += 1
                    sub = sub.data.get(Agent.DATA_NAME_SUBORDINATE, None)
        except Exception:
            pass

        return {
            "id": self.id,
            "name": self.name,
            "created_at": (
                Localization.get().serialize_datetime(self.created_at)
                if self.created_at
                else Localization.get().serialize_datetime(datetime.fromtimestamp(0))
            ),
            "no": self.no,
            "log_guid": self.log.guid,
            "log_version": len(self.log.updates),
            "log_length": len(self.log.logs),
            "paused": self.paused,
            "last_message": (
                Localization.get().serialize_datetime(self.last_message)
                if self.last_message
                else Localization.get().serialize_datetime(datetime.fromtimestamp(0))
            ),
            "type": self.type.value,
            "chat_model_name": chat_model_name,
            "chat_model_provider": chat_model_provider,
            "subordinate_count": subordinate_count,
            **self.output_data,
        }

    @staticmethod
    def log_to_all(
        type: Log.Type,
        heading: str | None = None,
        content: str | None = None,
        kvps: dict | None = None,
        temp: bool | None = None,
        update_progress: Log.ProgressUpdate | None = None,
        id: str | None = None,  # Add id parameter
        **kwargs,
    ) -> list[Log.LogItem]:
        items: list[Log.LogItem] = []
        for context in AgentContext.all():
            items.append(
                context.log.log(
                    type, heading, content, kvps, temp, update_progress, id, **kwargs
                )
            )
        return items

    def kill_process(self):
        if self.task:
            self.task.kill()

    def reset(self):
        self.kill_process()
        self.log.reset()
        self.root_agent = Agent(0, self.config, self)
        self.streaming_agent = None
        self.paused = False

    def nudge(self):
        self.kill_process()
        self.paused = False
        self.task = self.run_task(self.get_agent().monologue)
        return self.task

    def get_agent(self):
        return self.streaming_agent or self.root_agent

    def communicate(self, msg: "UserMessage", broadcast_level: int = 1):
        self.paused = False  # unpause if paused

        current_agent = self.get_agent()

        if self.task and self.task.is_alive():
            # set intervention messages to agent(s):
            intervention_agent = current_agent
            while intervention_agent and broadcast_level != 0:
                intervention_agent.intervention = msg
                broadcast_level -= 1
                intervention_agent = intervention_agent.data.get(
                    Agent.DATA_NAME_SUPERIOR, None
                )
        else:
            self.task = self.run_task(self._process_chain, current_agent, msg)

        return self.task

    def run_task(
        self, func: Callable[..., Coroutine[Any, Any, Any]], *args: Any, **kwargs: Any
    ):
        if not self.task:
            self.task = DeferredTask(
                thread_name=self.__class__.__name__,
            )
        self.task.start_task(func, *args, **kwargs)
        return self.task

    # this wrapper ensures that superior agents are called back if the chat was loaded from file and original callstack is gone
    async def _process_chain(self, agent: "Agent", msg: "UserMessage|str", user=True):
        try:
            msg_template = (
                agent.hist_add_user_message(msg)  # type: ignore
                if user
                else agent.hist_add_tool_result(
                    tool_name="call_subordinate", tool_result=msg  # type: ignore
                )
            )
            response = await agent.monologue()  # type: ignore
            superior = agent.data.get(Agent.DATA_NAME_SUPERIOR, None)
            if superior:
                response = await self._process_chain(superior, response, False)  # type: ignore
            return response
        except Exception as e:
            agent.handle_critical_exception(e)


# AgentConfig, UserMessage, LoopData are now imported from python.helpers.types

# intervention exception class - skips rest of message loop iteration
class InterventionException(Exception):
    pass


# killer exception class - not forwarded to LLM, cannot be fixed on its own, ends message loop


class HandledException(Exception):
    pass


class Agent:

    DATA_NAME_SUPERIOR = "_superior"
    DATA_NAME_SUBORDINATE = "_subordinate"
    DATA_NAME_CTX_WINDOW = "ctx_window"

    def __init__(
        self, number: int, config: AgentConfig, context: AgentContext | None = None
    ):

        # agent config
        self.config = config

        # agent context
        self.context = context or AgentContext(config=config, agent0=self)

        # non-config vars
        self.number = number
        self.agent_name = f"Fusion Swarms Agent {number + 1}"

        self.history = history.History(self)  # type: ignore[abstract]
        self.last_user_message: history.Message | None = None
        self.intervention: UserMessage | None = None
        self.data: dict[str, Any] = {}  # free data object all the tools can use

        asyncio.run(self.call_extensions("agent_init"))

    async def monologue(self):
        error_retries = 0  # counter for critical error retries
        while True:
            try:
                # loop data dictionary to pass to extensions
                self.loop_data = LoopData(user_message=self.last_user_message)
                # call monologue_start extensions
                await self.call_extensions("monologue_start", loop_data=self.loop_data)

                printer = PrintStyle(italic=True, font_color="#b3ffd9", padding=False)

                # let the agent run message loop until he stops it with a response tool
                while True:

                    self.context.streaming_agent = self  # mark self as current streamer
                    self.loop_data.iteration += 1
                    self.loop_data.params_temporary = {}  # clear temporary params

                    # call message_loop_start extensions
                    await self.call_extensions(
                        "message_loop_start", loop_data=self.loop_data
                    )

                    try:
                        # prepare LLM chain (model, system, history)
                        prompt = await self.prepare_prompt(loop_data=self.loop_data)

                        # call before_main_llm_call extensions
                        await self.call_extensions(
                            "before_main_llm_call", loop_data=self.loop_data
                        )

                        async def reasoning_callback(chunk: str, full: str):
                            await self.handle_intervention()
                            if chunk == full:
                                printer.print("Reasoning: ")  # start of reasoning
                            # Pass chunk and full data to extensions for processing
                            stream_data = {"chunk": chunk, "full": full}
                            await self.call_extensions(
                                "reasoning_stream_chunk",
                                loop_data=self.loop_data,
                                stream_data=stream_data,
                            )
                            # Stream masked chunk after extensions processed it
                            if stream_data.get("chunk"):
                                printer.stream(stream_data["chunk"])
                            # Use the potentially modified full text for downstream processing
                            await self.handle_reasoning_stream(stream_data["full"])

                        async def stream_callback(chunk: str, full: str):
                            await self.handle_intervention()
                            # output the agent response stream
                            if chunk == full:
                                printer.print("Response: ")  # start of response
                            # Pass chunk and full data to extensions for processing
                            stream_data = {"chunk": chunk, "full": full}
                            await self.call_extensions(
                                "response_stream_chunk",
                                loop_data=self.loop_data,
                                stream_data=stream_data,
                            )
                            # Stream masked chunk after extensions processed it
                            if stream_data.get("chunk"):
                                printer.stream(stream_data["chunk"])
                            # Use the potentially modified full text for downstream processing
                            await self.handle_response_stream(stream_data["full"])

                        # call main LLM
                        agent_response, _reasoning = await self.call_chat_model(
                            messages=prompt,
                            response_callback=stream_callback,
                            reasoning_callback=reasoning_callback,
                        )

                        # Notify extensions to finalize their stream filters
                        await self.call_extensions(
                            "reasoning_stream_end", loop_data=self.loop_data
                        )
                        await self.call_extensions(
                            "response_stream_end", loop_data=self.loop_data
                        )

                        await self.handle_intervention(agent_response)

                        if (
                            self.loop_data.last_response == agent_response
                        ):  # if assistant_response is the same as last message in history, let him know
                            # Append the assistant's response to the history
                            self.hist_add_ai_response(agent_response)
                            # Append warning message to the history
                            warning_msg = self.read_prompt("fw.msg_repeat.md")
                            self.hist_add_warning(message=warning_msg)
                            PrintStyle(font_color="orange", padding=True).print(
                                warning_msg
                            )
                            self.context.log.log(type="warning", content=warning_msg)

                        else:  # otherwise proceed with tool
                            # Append the assistant's response to the history
                            self.hist_add_ai_response(agent_response)
                            # process tools requested in agent message
                            tools_result = await self.process_tools(agent_response)
                            if tools_result:  # final response of message loop available
                                return tools_result  # break the execution if the task is done

                    # exceptions inside message loop:
                    except InterventionException as e:
                        error_retries = 0  # reset retry counter on user intervention
                        pass  # intervention message has been handled in handle_intervention(), proceed with conversation loop
                    except RepairableException as e:
                        # Forward repairable errors to the LLM, maybe it can fix them
                        msg = {"message": errors.format_error(e)}
                        await self.call_extensions("error_format", msg=msg)
                        self.hist_add_warning(msg["message"])
                        PrintStyle(font_color="red", padding=True).print(msg["message"])
                        self.context.log.log(type="error", content=msg["message"])
                    except Exception as e:
                        # Retry critical exceptions before failing
                        error_retries = await self.retry_critical_exception(
                            e, error_retries
                        )

                    finally:
                        # call message_loop_end extensions
                        await self.call_extensions(
                            "message_loop_end", loop_data=self.loop_data
                        )

            # exceptions outside message loop:
            except InterventionException as e:
                error_retries = 0  # reset retry counter on user intervention
                pass  # just start over
            except Exception as e:
                # Retry critical exceptions before failing
                error_retries = await self.retry_critical_exception(
                    e, error_retries
                )
            finally:
                self.context.streaming_agent = None  # unset current streamer
                # call monologue_end extensions
                await self.call_extensions("monologue_end", loop_data=self.loop_data)  # type: ignore

    async def prepare_prompt(self, loop_data: LoopData) -> list[BaseMessage]:
        self.context.log.set_progress("Building prompt")

        # call extensions before setting prompts
        await self.call_extensions("message_loop_prompts_before", loop_data=loop_data)

        # set system prompt and message history
        loop_data.system = await self.get_system_prompt(self.loop_data)
        loop_data.history_output = self.history.output()

        # and allow extensions to edit them
        await self.call_extensions("message_loop_prompts_after", loop_data=loop_data)

        # concatenate system prompt
        system_text = "\n\n".join(loop_data.system)

        # join extras
        extras = history.Message(  # type: ignore[abstract]
            False,
            content=self.read_prompt(
                "agent.context.extras.md",
                extras=dirty_json.stringify(
                    {**loop_data.extras_persistent, **loop_data.extras_temporary}
                ),
            ),
        ).output()
        loop_data.extras_temporary.clear()

        # convert history + extras to LLM format
        history_langchain: list[BaseMessage] = history.output_langchain(
            loop_data.history_output + extras
        )

        # build full prompt from system prompt, message history and extrS
        full_prompt: list[BaseMessage] = [
            SystemMessage(content=system_text),
            *history_langchain,
        ]
        full_text = ChatPromptTemplate.from_messages(full_prompt).format()

        # store as last context window content
        self.set_data(
            Agent.DATA_NAME_CTX_WINDOW,
            {
                "text": full_text,
                "tokens": tokens.approximate_tokens(full_text),
            },
        )

        return full_prompt

    async def retry_critical_exception(
        self, e: Exception, error_retries: int, delay: int = 1, max_retries: int = 1
    ) -> int:
        if error_retries >= max_retries:
            self.handle_critical_exception(e)

        error_message = errors.format_error(e)
        
        self.context.log.log(
            type="warning", content="Critical error occurred, retrying..."
        )
        PrintStyle(font_color="orange", padding=True).print(
            "Critical error occurred, retrying..."
        )
        await asyncio.sleep(delay)
        agent_facing_error = self.read_prompt(
            "fw.msg_critical_error.md", error_message=error_message
        )
        self.hist_add_warning(message=agent_facing_error)
        PrintStyle(font_color="orange", padding=True).print(
            agent_facing_error
        )
        return error_retries + 1

    def handle_critical_exception(self, exception: Exception):
        if isinstance(exception, HandledException):
            raise exception  # Re-raise the exception to kill the loop
        elif isinstance(exception, asyncio.CancelledError):
            # Handling for asyncio.CancelledError
            PrintStyle(font_color="white", background_color="red", padding=True).print(
                f"Context {self.context.id} terminated during message loop"
            )
            raise HandledException(
                exception
            )  # Re-raise the exception to cancel the loop
        else:
            # Handling for general exceptions
            error_text = errors.error_text(exception)
            error_message = errors.format_error(exception)

            # Mask secrets in error messages
            PrintStyle(font_color="red", padding=True).print(error_message)
            self.context.log.log(
                type="error",
                heading="Error",
                content=error_message,
                kvps={"text": error_text},
            )
            PrintStyle(font_color="red", padding=True).print(
                f"{self.agent_name}: {error_text}"
            )

            raise HandledException(exception)  # Re-raise the exception to kill the loop

    async def get_system_prompt(self, loop_data: LoopData) -> list[str]:
        system_prompt: list[str] = []
        await self.call_extensions(
            "system_prompt", system_prompt=system_prompt, loop_data=loop_data
        )
        return system_prompt

    def parse_prompt(self, _prompt_file: str, **kwargs):
        dirs = subagents.get_paths(self, "prompts")
        prompt = files.parse_file(
            _prompt_file, _directories=dirs, _agent=self, **kwargs
        )
        return prompt

    def read_prompt(self, file: str, **kwargs) -> str:
        dirs = subagents.get_paths(self, "prompts")
        prompt = files.read_prompt_file(file, _directories=dirs, _agent=self, **kwargs)
        if files.is_full_json_template(prompt):
            prompt = files.remove_code_fences(prompt)
        return prompt

    def get_data(self, field: str):
        return self.data.get(field, None)

    def set_data(self, field: str, value):
        self.data[field] = value

    def hist_add_message(
        self, ai: bool, content: history.MessageContent, tokens: int = 0
    ):
        self.last_message = datetime.now(timezone.utc)
        # Allow extensions to process content before adding to history
        content_data = {"content": content}
        asyncio.run(
            self.call_extensions("hist_add_before", content_data=content_data, ai=ai)
        )
        return self.history.add_message(
            ai=ai, content=content_data["content"], tokens=tokens
        )

    def hist_add_user_message(self, message: UserMessage, intervention: bool = False):
        self.history.new_topic()  # user message starts a new topic in history

        # load message template based on intervention
        if intervention:
            content = self.parse_prompt(
                "fw.intervention.md",
                message=message.message,
                attachments=message.attachments,
                system_message=message.system_message,
            )
        else:
            content = self.parse_prompt(
                "fw.user_message.md",
                message=message.message,
                attachments=message.attachments,
                system_message=message.system_message,
            )

        # remove empty parts from template
        if isinstance(content, dict):
            content = {k: v for k, v in content.items() if v}

        # add to history
        msg = self.hist_add_message(False, content=content)  # type: ignore
        self.last_user_message = msg
        return msg

    def hist_add_ai_response(self, message: str):
        self.loop_data.last_response = message
        content = self.parse_prompt("fw.ai_response.md", message=message)
        return self.hist_add_message(True, content=content)

    def hist_add_warning(self, message: history.MessageContent):
        content = self.parse_prompt("fw.warning.md", message=message)
        return self.hist_add_message(False, content=content)

    def hist_add_tool_result(self, tool_name: str, tool_result: str, **kwargs):
        data = {
            "tool_name": tool_name,
            "tool_result": tool_result,
            **kwargs,
        }
        asyncio.run(self.call_extensions("hist_add_tool_result", data=data))
        return self.hist_add_message(False, content=data)

    def concat_messages(
        self,
        messages,
        start_index: int | None = None,
        end_index: int | None = None,
        topic_filter: str | None = None,
        only_current_topic: bool = False,
    ):
        """
        Concatenate messages from history with optional filtering.

        Args:
            messages: Legacy parameter (unused, for backward compat)
            start_index: Start from this message index (0-based)
            end_index: End at this message index (exclusive)
            topic_filter: Only include messages with this topic keyword in summary
            only_current_topic: If True, only return current topic messages
        """
        return self.history.output_text(
            human_label="user",
            ai_label="assistant",
            start_index=start_index,
            end_index=end_index,
            topic_filter=topic_filter,
            only_current_topic=only_current_topic,
        )

    def get_chat_model(self):
        return models.get_chat_model(
            self.config.chat_model.provider,
            self.config.chat_model.name,
            model_config=self.config.chat_model,
            **self.config.chat_model.build_kwargs(),
        )

    def get_utility_model(self):
        return models.get_chat_model(
            self.config.utility_model.provider,
            self.config.utility_model.name,
            model_config=self.config.utility_model,
            **self.config.utility_model.build_kwargs(),
        )

    def get_browser_model(self):
        return models.get_browser_model(
            self.config.browser_model.provider,
            self.config.browser_model.name,
            model_config=self.config.browser_model,
            **self.config.browser_model.build_kwargs(),
        )

    def get_embedding_model(self):
        return models.get_embedding_model(
            self.config.embeddings_model.provider,
            self.config.embeddings_model.name,
            model_config=self.config.embeddings_model,
            **self.config.embeddings_model.build_kwargs(),
        )

    async def call_utility_model(
        self,
        system: str,
        message: str,
        callback: Callable[[str], Awaitable[None]] | None = None,
        background: bool = False,
    ):
        model = self.get_utility_model()

        # call extensions
        call_data = {
            "model": model,
            "system": system,
            "message": message,
            "callback": callback,
            "background": background,
        }
        await self.call_extensions("util_model_call_before", call_data=call_data)

        # propagate stream to callback if set
        async def stream_callback(chunk: str, total: str):
            if call_data["callback"]:
                await call_data["callback"](chunk)

        response, _reasoning = await call_data["model"].unified_call(
            system_message=call_data["system"],
            user_message=call_data["message"],
            response_callback=stream_callback if call_data["callback"] else None,
            rate_limiter_callback=(
                self.rate_limiter_callback if not call_data["background"] else None
            ),
            agent=self,
        )

        return response

    async def call_chat_model(
        self,
        messages: list[BaseMessage],
        response_callback: Callable[[str, str], Awaitable[None]] | None = None,
        reasoning_callback: Callable[[str, str], Awaitable[None]] | None = None,
        background: bool = False,
    ):
        response = ""

        # model class
        model = self.get_chat_model()

        # call model
        response, reasoning = await model.unified_call(
            messages=messages,
            reasoning_callback=reasoning_callback,
            response_callback=response_callback,
            rate_limiter_callback=(
                self.rate_limiter_callback if not background else None
            ),
            agent=self,
        )

        return response, reasoning

    async def rate_limiter_callback(
        self, message: str, key: str, total: int, limit: int
    ):
        # show the rate limit waiting in a progress bar, no need to spam the chat history
        self.context.log.set_progress(message, True)
        return False

    async def handle_intervention(self, progress: str = ""):
        while self.context.paused:
            await asyncio.sleep(0.1)  # wait if paused
        if (
            self.intervention
        ):  # if there is an intervention message, but not yet processed
            msg = self.intervention
            self.intervention = None  # reset the intervention message
            # If a tool was running, save its progress to history
            last_tool = self.loop_data.current_tool
            if last_tool:
                tool_progress = last_tool.progress.strip()
                if tool_progress:
                    self.hist_add_tool_result(last_tool.name, tool_progress)
                    last_tool.set_progress(None)
            if progress.strip():
                self.hist_add_ai_response(progress)
            # append the intervention message
            self.hist_add_user_message(msg, intervention=True)
            raise InterventionException(msg)

    async def wait_if_paused(self):
        while self.context.paused:
            await asyncio.sleep(0.1)

    async def process_tools(self, msg: str):
        # Cortex: check for externally injected tool call
        injected = self.get_data("_cortex_injected_tool")
        if injected and injected.get("tool_name"):
            self.set_data("_cortex_injected_tool", None)
            self.set_data("_cortex_last_outcome", "success")
            PrintStyle(font_color="cyan", padding=True).print(
                f"[Cortex] Executing injected tool: {injected['tool_name']}"
            )
            # Skip all parsing — use the injected tool call directly
            tool_request = injected
            # Jump to the tool_request processing (skip to line with "if tool_request is not None:")
            # We set it here and let the normal flow handle it
        else:
            # search for tool usage requests in agent message
            tool_request = extract_tools.json_parse_dirty(msg)

        # Cortex Response Translator: if json_parse_dirty failed and model
        # needs translation, try the utility model to rescue the tool call.
        if tool_request is None and self.get_data("_cortex_needs_translation"):
            try:
                from python.helpers.cortex.response_translator import translate_response
                translated = await translate_response(self, msg)
                if translated and translated.get("tool_name"):
                    tool_request = translated
                    self.set_data("_cortex_last_outcome", "translated")
                    PrintStyle(font_color="cyan", padding=True).print(
                        f"[Cortex] Translated tool call: {translated['tool_name']}"
                    )
            except Exception:
                pass  # Never break the agent loop

        # Fallback: Check if the model hallucinated python code block instead of JSON
        if tool_request is None and "```python" in msg:
             import re
             match = re.search(r"(\w+)\s*\((.*)\)", msg)
             if match:
                 potential_tool = match.group(1)
                 PrintStyle(font_color="red", padding=True).print(f"RAW MESSAGE CONTENT (Hallucinated Code): {msg}")
                 warning_msg = f"SYSTEM: You are writing Python code to call tool '{potential_tool}' instead of using JSON. STOP. Respond ONLY with the JSON format described in the system prompt."
                 self.hist_add_warning(warning_msg)
                 self.context.log.log(type="error", content=f"{self.agent_name}: {warning_msg}")
                 return None

        # Fallback: If no JSON found at all but msg has substantial text,
        # auto-wrap it as a response tool call so the agent doesn't loop forever.
        # Kicks in immediately — no retry threshold needed.
        if tool_request is None and len(msg.strip()) > 20:
            stripped = msg.strip()
            PrintStyle(font_color="yellow", padding=True).print(
                f"[Auto-Recovery] Wrapping plain text as response (no JSON found)"
            )
            tool_request = {
                "tool_name": "response",
                "tool_args": {"text": stripped[:3000]},
            }
            self.loop_data.misformat_retries = 0

        # Fallback: JSON parsed but missing tool_name — try to extract text content.
        # Kicks in immediately to prevent misformat error loops.
        if tool_request is not None and not tool_request.get("tool_name"):
            extracted_text = (
                tool_request.get("text")
                or tool_request.get("content")
                or tool_request.get("message")
                or tool_request.get("response")
                or tool_request.get("answer")
                or tool_request.get("output")
                or tool_request.get("result")
            )
            if extracted_text:
                PrintStyle(font_color="yellow", padding=True).print(
                    f"[Auto-Recovery] JSON has no tool_name but found text content, wrapping as response"
                )
                tool_request = {
                    "tool_name": "response",
                    "tool_args": {"text": str(extracted_text)[:3000]},
                }
                self.loop_data.misformat_retries = 0

        if tool_request is not None:
            raw_tool_name = tool_request.get("tool_name", "")  # Get the raw tool name

            # Cortex: if tool_name is missing and model needs translation, try translator
            if not raw_tool_name and self.get_data("_cortex_needs_translation"):
                try:
                    from python.helpers.cortex.response_translator import translate_response
                    translated = await translate_response(self, msg)
                    if translated and translated.get("tool_name"):
                        tool_request = translated
                        raw_tool_name = translated["tool_name"]
                        tool_args = translated.get("tool_args", {})
                        self.set_data("_cortex_last_outcome", "translated")
                        PrintStyle(font_color="cyan", padding=True).print(
                            f"[Cortex] Translated tool call: {raw_tool_name}"
                        )
                except Exception:
                    pass  # Fall through to normal misformat handling

            # If tool_name is missing/empty, try one more auto-recovery before erroring
            if not raw_tool_name:
                # Try to extract any text content from the parsed JSON to wrap as response
                fallback_text = (
                    tool_request.get("text") or tool_request.get("content")
                    or tool_request.get("message") or tool_request.get("response")
                    or tool_request.get("answer") or tool_request.get("output")
                    or tool_request.get("result")
                )
                if fallback_text:
                    PrintStyle(font_color="yellow", padding=True).print(
                        f"[Auto-Recovery] Missing tool_name but found text content in JSON, wrapping as response"
                    )
                    raw_tool_name = "response"
                    tool_request = {"tool_name": "response", "tool_args": {"text": str(fallback_text)[:3000]}}
                    self.loop_data.misformat_retries = 0
                else:
                    self.loop_data.misformat_retries += 1
                    if self.loop_data.misformat_retries >= 5:
                        error_msg = f"{self.agent_name} ERROR: Model repeatedly failed to provide 'tool_name' after {self.loop_data.misformat_retries} attempts. Aborting task."
                        PrintStyle(font_color="white", background_color="red", padding=True).print(error_msg)
                        self.context.log.log(type="error", content=error_msg)
                        return Response(message=error_msg, break_loop=True)

                    PrintStyle(font_color="red", padding=True).print(f"RAW MESSAGE CONTENT (Missing tool_name): {msg[:300]}")
                    warning_msg_misformat = self.read_prompt("fw.msg_misformat.md")
                    self.hist_add_warning(warning_msg_misformat)
                    self.context.log.log(
                        type="warning",
                        content=f"{self.agent_name}: Message misformat, 'tool_name' field missing.",
                    )
                    return None # Continue loop to retry

            tool_args = tool_request.get("tool_args", {})

            # Valid tool_name found — reset misformat counter
            self.loop_data.misformat_retries = 0

            # Cortex: record success if not already recorded as translated
            if not self.get_data("_cortex_last_outcome"):
                self.set_data("_cortex_last_outcome", "success")

            tool_name = raw_tool_name  # Initialize tool_name with raw_tool_name
            tool_method = None  # Initialize tool_method

            # Split raw_tool_name into tool_name and tool_method if applicable
            if ":" in raw_tool_name:
                tool_name, tool_method = raw_tool_name.split(":", 1)

            tool = None  # Initialize tool to None

            # Try getting tool from MCP first
            try:
                import python.helpers.mcp_handler as mcp_helper

                mcp_tool_candidate = mcp_helper.MCPConfig.get_instance().get_tool(
                    self, tool_name
                )
                if mcp_tool_candidate:
                    tool = mcp_tool_candidate
            except ImportError:
                PrintStyle(
                    background_color="black", font_color="yellow", padding=True
                ).print("MCP helper module not found. Skipping MCP tool lookup.")
            except Exception as e:
                PrintStyle(
                    background_color="black", font_color="red", padding=True
                ).print(f"Failed to get MCP tool '{tool_name}': {e}")

            # Fallback to local get_tool if MCP tool was not found or MCP lookup failed
            if not tool:
                tool = self.get_tool(
                    name=tool_name,
                    method=tool_method,
                    args=tool_args,
                    message=msg,
                    loop_data=self.loop_data,
                )

            if tool:
                # ANTI-MENU GUARD: Reject "response" tool when agent outputs a task list or menu
                # instead of doing actual work. Force it to use action tools instead.
                if tool_name == "response" and self.loop_data.iteration <= 2:
                    resp_text = str(tool_args.get("text", "") or tool_args.get("message", ""))
                    _lower = resp_text.lower()
                    
                    # Check for keywords that imply legitimate response content (plans, examples, refinement)
                    _is_legitimate_content = any(k in _lower for k in ["example", "plan", "refine", "format", "constraint", "step-by-step", "clarif", "request_denied", "violation"])

                    _is_menu = (
                        ("which" in _lower and ("want" in _lower or "pick" in _lower or "choose" in _lower) and "?" in _lower) # Ensure it's a question
                        # or any(f"\n{c})" in resp_text or f"\n{c} )" in resp_text for c in "ABCDEF") # DISABLED: Too aggressive against examples
                        or ("remaining tasks" in _lower and ("critical" in _lower or "priority" in _lower))
                        or (_lower.count("time:") >= 3)  # time estimates
                        or ("status:" in _lower and "fix" in _lower and len(resp_text) > 500)
                    )
                    
                    if _is_menu and not _is_legitimate_content:
                        # --- DEBUG: LOG THE CAUSE OF THE LOOP ---
                        with open("logs/loop_debug.log", "a") as f:
                            f.write(f"\n[REJECTED] {datetime.now().isoformat()}\nTEXT: {resp_text[:500]}...\n")
                        
                        # --- CRITICAL FIX: Add the rejected text to history so the agent KNOWS it failed ---
                        self.hist_add_ai_response(resp_text)

                        # --- CIRCUIT BREAKER ---
                        # If we have already rejected a menu once, do not loop forever.
                        # Just force a generic "Working on it..." response or let it pass with a heavy warning.
                        if self.loop_data.misformat_retries >= 1:
                             PrintStyle(font_color="yellow", padding=True).print(f"ANTI-MENU GUARD: Circuit breaker triggered. Forcing STOP.")
                             self.context.log.log(type="warning", content="Anti-Menu Guard: Forcing STOP response.")
                             return Response(message="REQUEST_DENIED: Policy Violation. (Menu/Task List rejected).", break_loop=True)
                        else:
                            menu_warning = (
                                "SYSTEM ERROR: You used the 'response' tool to present a menu/task-list instead of executing. "
                                "DO NOT list tasks or ask the user to choose. EXECUTE the work NOW. "
                                "Use file_ops, code_execution_tool, or call_subordinate to DO the work. "
                                "Start with the most critical action immediately."
                            )
                            self.hist_add_warning(menu_warning)
                            PrintStyle(font_color="red", padding=True).print(f"ANTI-MENU GUARD: Rejected menu response, forcing action")
                            self.context.log.log(type="warning", content="Agent tried to output menu — forcing action mode")
                            self.loop_data.misformat_retries += 1
                            return None  # Force retry

                self.loop_data.current_tool = tool  # type: ignore
                try:
                    await self.handle_intervention()

                    # Call tool hooks for compatibility
                    await tool.before_execution(**tool_args)
                    await self.handle_intervention()

                    # Allow extensions to preprocess tool arguments
                    await self.call_extensions(
                        "tool_execute_before",
                        tool_args=tool_args or {},
                        tool_name=tool_name,
                    )

                    response = await tool.execute(**tool_args)
                    await self.handle_intervention()

                    # Allow extensions to postprocess tool response
                    await self.call_extensions(
                        "tool_execute_after", response=response, tool_name=tool_name
                    )

                    await tool.after_execution(response)
                    await self.handle_intervention()

                    if response.break_loop:
                        return response.message
                finally:
                    self.loop_data.current_tool = None
            else:
                error_detail = (
                    f"Tool '{raw_tool_name}' not found or could not be initialized."
                )
                self.hist_add_warning(error_detail)
                PrintStyle(font_color="red", padding=True).print(error_detail)
                self.context.log.log(
                    type="error", content=f"{self.agent_name}: {error_detail}"
                )
        else:
            # Cortex: record failure outcome
            self.set_data("_cortex_last_outcome", "failure")

            # Auto-recovery: if we've already retried once and there's ANY text,
            # wrap it as a response rather than looping with errors
            stripped_msg = msg.strip() if msg else ""
            if self.loop_data.misformat_retries >= 1 and len(stripped_msg) > 0:
                PrintStyle(font_color="yellow", padding=True).print(
                    f"[Auto-Recovery] No valid JSON after {self.loop_data.misformat_retries} retries, wrapping as response"
                )
                self.loop_data.misformat_retries = 0
                tool = self.get_tool(
                    name="response",
                    args={"text": stripped_msg[:3000]},
                    message=msg,
                    loop_data=self.loop_data,
                )
                if tool:
                    response = await tool.execute(text=stripped_msg[:3000])
                    await tool.after_execution(response)
                    if response.break_loop:
                        return response.message
                return None

            # Check for retry limit
            self.loop_data.misformat_retries += 1
            if self.loop_data.misformat_retries >= 5:
                error_msg = f"{self.agent_name} ERROR: Model repeatedly failed to output valid JSON after {self.loop_data.misformat_retries} attempts. Aborting task to prevent loop."
                PrintStyle(font_color="white", background_color="red", padding=True).print(error_msg)
                self.context.log.log(type="error", content=error_msg)
                return Response(message=error_msg, break_loop=True)

            # First failure: warn the model and let it retry once
            PrintStyle(font_color="red", padding=True).print(f"RAW MESSAGE CONTENT (Misformat): {msg[:300]}")
            warning_msg_misformat = self.read_prompt("fw.msg_misformat.md")
            self.hist_add_warning(warning_msg_misformat)
            self.context.log.log(
                type="warning",
                content=f"{self.agent_name}: Message misformat, no valid tool request found. Auto-recovery will engage on next attempt.",
            )

    async def handle_reasoning_stream(self, stream: str):
        await self.handle_intervention()
        await self.call_extensions(
            "reasoning_stream",
            loop_data=self.loop_data,
            text=stream,
        )

    async def handle_response_stream(self, stream: str):
        await self.handle_intervention()
        try:
            if len(stream) < 25:
                return  # no reason to try
            response = DirtyJson.parse_string(stream)
            if isinstance(response, dict):
                await self.call_extensions(
                    "response_stream",
                    loop_data=self.loop_data,
                    text=stream,
                    parsed=response,
                )

        except Exception as e:
            pass

    def get_tool(
        self,
        name: str,
        method: str | None,
        args: dict,
        message: str,
        loop_data: LoopData | None,
        **kwargs,
    ):
        from python.tools.unknown import Unknown
        from python.helpers.tool import Tool

        classes = []

        # search for tools in agent's folder hierarchy
        paths = subagents.get_paths(self, "tools", name + ".py", default_root="python")
        for path in paths:
            try:
                classes = extract_tools.load_classes_from_file(path, Tool)  # type: ignore[arg-type]
                break
            except Exception:
                continue

        tool_class = classes[0] if classes else Unknown
        return tool_class(
            agent=self,
            name=name,
            method=method,
            args=args,
            message=message,
            loop_data=loop_data,
            **kwargs,
        )

    async def call_extensions(self, extension_point: str, **kwargs) -> Any:
        return await call_extensions(
            extension_point=extension_point, agent=self, **kwargs
        )
