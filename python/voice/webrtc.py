"""
WebRTC Voice Integration — RT-002.

Browser-native low-latency voice via WebRTC data channels and media streams.
Provides signaling server, ICE candidate handling, and audio track management
for real-time voice conversations in the browser.
"""

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("FusionWebRTC")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

@dataclass
class ICEServer:
    """ICE server configuration for NAT traversal."""
    urls: List[str] = field(default_factory=lambda: ["stun:stun.l.google.com:19302"])
    username: str = ""
    credential: str = ""


@dataclass
class WebRTCConfig:
    """WebRTC session configuration."""
    ice_servers: List[ICEServer] = field(default_factory=lambda: [ICEServer()])
    audio_codec: str = "opus"       # Preferred audio codec
    sample_rate: int = 48000        # WebRTC default
    channels: int = 1
    enable_noise_suppression: bool = True
    enable_echo_cancellation: bool = True
    enable_auto_gain: bool = True
    max_bitrate: int = 32000        # Audio bitrate in bps
    dtx: bool = True                # Discontinuous transmission


@dataclass
class RTCSessionDescription:
    """SDP offer/answer."""
    type: str = ""   # "offer" or "answer"
    sdp: str = ""


@dataclass
class RTCIceCandidate:
    """ICE candidate for connectivity checks."""
    candidate: str = ""
    sdp_mid: str = ""
    sdp_m_line_index: int = 0


# ---------------------------------------------------------------------------
# Signaling Protocol
# ---------------------------------------------------------------------------

class SignalingMessage:
    """WebRTC signaling message types."""
    OFFER = "offer"
    ANSWER = "answer"
    ICE_CANDIDATE = "ice_candidate"
    SESSION_START = "session_start"
    SESSION_END = "session_end"
    AUDIO_CONFIG = "audio_config"
    ERROR = "error"


# ---------------------------------------------------------------------------
# WebRTC Peer Connection (server-side)
# ---------------------------------------------------------------------------

class WebRTCPeer:
    """
    Server-side WebRTC peer representing a browser connection.

    Manages SDP negotiation, ICE candidates, and audio track bridging
    to a RealtimeVoiceSession.
    """

    def __init__(self, peer_id: str, config: WebRTCConfig):
        self.peer_id = peer_id
        self.config = config
        self.state = "new"  # new, connecting, connected, disconnected, failed
        self._local_description: Optional[RTCSessionDescription] = None
        self._remote_description: Optional[RTCSessionDescription] = None
        self._ice_candidates: List[RTCIceCandidate] = []
        self._remote_candidates: List[RTCIceCandidate] = []
        self._voice_session = None
        self._on_audio_track: Optional[Callable] = None
        self._pc = None  # aiortc.RTCPeerConnection if available

    async def initialize(self):
        """Initialize the peer connection (requires aiortc)."""
        try:
            from aiortc import RTCPeerConnection, RTCConfiguration, RTCIceServer

            ice_servers = [
                RTCIceServer(urls=s.urls, username=s.username or None,
                             credential=s.credential or None)
                for s in self.config.ice_servers
            ]
            rtc_config = RTCConfiguration(iceServers=ice_servers)
            self._pc = RTCPeerConnection(configuration=rtc_config)

            @self._pc.on("connectionstatechange")
            async def on_connection_state():
                self.state = self._pc.connectionState
                logger.info(f"WebRTC peer {self.peer_id} state: {self.state}")

            @self._pc.on("track")
            async def on_track(track):
                if track.kind == "audio":
                    logger.info(f"WebRTC peer {self.peer_id}: audio track received")
                    if self._on_audio_track:
                        await self._on_audio_track(track)
                    asyncio.ensure_future(self._consume_audio_track(track))

            logger.info(f"WebRTC peer {self.peer_id} initialized with aiortc")

        except ImportError:
            logger.warning("aiortc not available — WebRTC will use signaling-only mode")
            self._pc = None

    async def create_offer(self) -> RTCSessionDescription:
        """Create an SDP offer."""
        if self._pc:
            from aiortc import MediaStreamTrack
            # Add audio transceiver
            self._pc.addTransceiver("audio", direction="sendrecv")
            offer = await self._pc.createOffer()
            await self._pc.setLocalDescription(offer)
            self._local_description = RTCSessionDescription(
                type=offer.type, sdp=offer.sdp
            )
        else:
            # Signaling-only mode — generate minimal SDP
            self._local_description = RTCSessionDescription(
                type="offer",
                sdp=self._generate_minimal_sdp("offer"),
            )
        return self._local_description

    async def create_answer(self, offer: RTCSessionDescription) -> RTCSessionDescription:
        """Create an SDP answer from a remote offer."""
        self._remote_description = offer
        if self._pc:
            from aiortc import RTCSessionDescription as AioRTCSD
            await self._pc.setRemoteDescription(
                AioRTCSD(type=offer.type, sdp=offer.sdp)
            )
            answer = await self._pc.createAnswer()
            await self._pc.setLocalDescription(answer)
            self._local_description = RTCSessionDescription(
                type=answer.type, sdp=answer.sdp
            )
        else:
            self._local_description = RTCSessionDescription(
                type="answer",
                sdp=self._generate_minimal_sdp("answer"),
            )
        return self._local_description

    async def set_remote_description(self, desc: RTCSessionDescription):
        """Set the remote SDP description."""
        self._remote_description = desc
        if self._pc:
            from aiortc import RTCSessionDescription as AioRTCSD
            await self._pc.setRemoteDescription(
                AioRTCSD(type=desc.type, sdp=desc.sdp)
            )

    async def add_ice_candidate(self, candidate: RTCIceCandidate):
        """Add a remote ICE candidate."""
        self._remote_candidates.append(candidate)
        if self._pc and candidate.candidate:
            try:
                from aiortc import RTCIceCandidate as AioCandidate
                # Parse candidate string
                await self._pc.addIceCandidate(candidate.candidate)
            except Exception as e:
                logger.warning(f"Failed to add ICE candidate: {e}")

    def bind_voice_session(self, session):
        """Bind a RealtimeVoiceSession to this peer."""
        from python.voice.realtime import RealtimeVoiceSession
        self._voice_session = session

    async def send_audio(self, pcm_data: bytes):
        """Send audio data to the remote peer."""
        if self._pc:
            # In a real implementation, this would encode and send via the audio track
            pass

    async def _consume_audio_track(self, track):
        """Consume incoming audio from the remote peer's track."""
        try:
            while True:
                frame = await track.recv()
                if self._voice_session:
                    pcm = frame.to_ndarray().tobytes()
                    await self._voice_session.feed_audio(pcm)
        except Exception as e:
            logger.debug(f"Audio track ended: {e}")

    async def close(self):
        """Close the peer connection."""
        if self._pc:
            await self._pc.close()
        self.state = "disconnected"

    def _generate_minimal_sdp(self, sdp_type: str) -> str:
        """Generate minimal SDP for signaling-only mode."""
        return (
            f"v=0\r\n"
            f"o=fusion {uuid.uuid4().int % 10**10} 2 IN IP4 0.0.0.0\r\n"
            f"s=FusionVoice\r\n"
            f"t=0 0\r\n"
            f"m=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
            f"c=IN IP4 0.0.0.0\r\n"
            f"a=rtpmap:111 opus/48000/2\r\n"
            f"a=fmtp:111 minptime=10;useinbandfec=1\r\n"
            f"a=sendrecv\r\n"
        )


# ---------------------------------------------------------------------------
# WebRTC Signaling Server
# ---------------------------------------------------------------------------

class WebRTCSignalingServer:
    """
    WebSocket-based signaling server for WebRTC peer negotiation.

    Handles SDP offer/answer exchange, ICE candidate trickling,
    and session lifecycle management. Each connected client gets
    a WebRTCPeer bound to a RealtimeVoiceSession.
    """

    def __init__(self, config: Optional[WebRTCConfig] = None):
        self.config = config or WebRTCConfig()
        self._peers: Dict[str, WebRTCPeer] = {}

    async def handle_signaling(self, websocket: Any, path: str = ""):
        """Handle WebSocket signaling for a WebRTC client."""
        peer_id = str(uuid.uuid4())[:12]
        peer = WebRTCPeer(peer_id, self.config)
        await peer.initialize()
        self._peers[peer_id] = peer

        async def send(msg: Dict):
            try:
                await websocket.send(json.dumps(msg))
            except Exception:
                pass

        # Create voice session and bind
        from python.voice.realtime import RealtimeVoiceSession, RealtimeSessionConfig
        voice_config = RealtimeSessionConfig(
            sample_rate=self.config.sample_rate,
            channels=self.config.channels,
        )
        voice_session = RealtimeVoiceSession(voice_config)
        peer.bind_voice_session(voice_session)

        # Wire voice session audio output to WebRTC peer
        async def on_voice_audio(chunk: bytes):
            await peer.send_audio(chunk)

        voice_session.on_audio_output(on_voice_audio)

        await send({
            "type": SignalingMessage.SESSION_START,
            "peer_id": peer_id,
            "ice_servers": [
                {"urls": s.urls, "username": s.username, "credential": s.credential}
                for s in self.config.ice_servers
            ],
        })

        try:
            async for raw in websocket:
                try:
                    msg = json.loads(raw)
                except (json.JSONDecodeError, TypeError):
                    continue

                msg_type = msg.get("type", "")

                if msg_type == SignalingMessage.OFFER:
                    offer = RTCSessionDescription(
                        type=msg.get("sdp_type", "offer"),
                        sdp=msg.get("sdp", ""),
                    )
                    answer = await peer.create_answer(offer)
                    await send({
                        "type": SignalingMessage.ANSWER,
                        "sdp_type": answer.type,
                        "sdp": answer.sdp,
                    })

                elif msg_type == SignalingMessage.ANSWER:
                    desc = RTCSessionDescription(
                        type=msg.get("sdp_type", "answer"),
                        sdp=msg.get("sdp", ""),
                    )
                    await peer.set_remote_description(desc)

                elif msg_type == SignalingMessage.ICE_CANDIDATE:
                    candidate = RTCIceCandidate(
                        candidate=msg.get("candidate", ""),
                        sdp_mid=msg.get("sdpMid", ""),
                        sdp_m_line_index=msg.get("sdpMLineIndex", 0),
                    )
                    await peer.add_ice_candidate(candidate)

                elif msg_type == SignalingMessage.AUDIO_CONFIG:
                    # Update voice session config
                    if "voice" in msg:
                        voice_session.config.voice.name = msg["voice"]
                    if "speed" in msg:
                        voice_session.config.voice.speed = float(msg["speed"])
                    await send({"type": "config_updated", **voice_session.to_dict()})

                elif msg_type == SignalingMessage.SESSION_END:
                    break

        except Exception as e:
            logger.error(f"WebRTC signaling error for peer {peer_id}: {e}")
        finally:
            await peer.close()
            del self._peers[peer_id]

    def get_active_peers(self) -> List[Dict[str, Any]]:
        return [
            {"peer_id": p.peer_id, "state": p.state}
            for p in self._peers.values()
        ]


# ---------------------------------------------------------------------------
# REST API registration
# ---------------------------------------------------------------------------

def register_webrtc_routes(app: Any):
    """Register WebRTC-related REST API routes."""
    from flask import jsonify, request

    @app.route("/voice/v1/webrtc/ice-servers", methods=["GET"])
    def get_ice_servers():
        config = WebRTCConfig()
        return jsonify({
            "ice_servers": [
                {"urls": s.urls, "username": s.username, "credential": s.credential}
                for s in config.ice_servers
            ]
        })

    @app.route("/voice/v1/webrtc/sessions", methods=["GET"])
    def list_webrtc_sessions():
        server = get_signaling_server()
        return jsonify({"sessions": server.get_active_peers()})

    logger.info("WebRTC V1 routes registered")


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_signaling_server: Optional[WebRTCSignalingServer] = None


def get_signaling_server(**kwargs) -> WebRTCSignalingServer:
    global _signaling_server
    if _signaling_server is None:
        _signaling_server = WebRTCSignalingServer(**kwargs)
    return _signaling_server
