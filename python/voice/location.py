"""
Location Services - IP geolocation and GPS support.

Provides location context for agents when relevant.
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("FusionLocation")


class LocationService:
    """
    Location service using IP geolocation and optional GPS.

    Primary: IP-based geolocation (works everywhere)
    Secondary: GPS via gpsd (if available on Linux)
    """

    def __init__(self):
        self._cached_location: Optional[Dict] = None

    async def get_location(self, use_gps: bool = False) -> Dict[str, Any]:
        """Get current location."""
        if use_gps:
            gps_loc = await self._get_gps_location()
            if gps_loc:
                self._cached_location = gps_loc
                return gps_loc

        ip_loc = await self._get_ip_location()
        if ip_loc:
            self._cached_location = ip_loc
            return ip_loc

        if self._cached_location:
            return {**self._cached_location, "cached": True}

        return {"error": "Location unavailable"}

    async def _get_ip_location(self) -> Optional[Dict]:
        """Get location via IP geolocation."""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "http://ip-api.com/json/?fields=status,country,regionName,city,lat,lon,timezone,isp",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("status") == "success":
                            return {
                                "source": "ip",
                                "latitude": data.get("lat"),
                                "longitude": data.get("lon"),
                                "city": data.get("city"),
                                "region": data.get("regionName"),
                                "country": data.get("country"),
                                "timezone": data.get("timezone"),
                                "isp": data.get("isp"),
                            }
        except Exception as e:
            logger.debug(f"IP geolocation failed: {e}")
        return None

    async def _get_gps_location(self) -> Optional[Dict]:
        """Get location via GPS (gpsd)."""
        try:
            import gpsd
            gpsd.connect()
            packet = gpsd.get_current()
            if packet.mode >= 2:
                return {
                    "source": "gps",
                    "latitude": packet.lat,
                    "longitude": packet.lon,
                    "altitude": getattr(packet, "alt", None),
                    "speed": getattr(packet, "hspeed", None),
                    "time": str(getattr(packet, "time", "")),
                }
        except ImportError:
            logger.debug("gpsd not available")
        except Exception as e:
            logger.debug(f"GPS error: {e}")
        return None

    async def get_timezone(self) -> str:
        """Get the current timezone."""
        loc = await self.get_location()
        tz = loc.get("timezone")
        if tz:
            return tz
        # Fallback to system timezone
        try:
            import time
            return time.tzname[0]
        except Exception:
            return "UTC"


# Singleton
_location: Optional[LocationService] = None


def get_location_service() -> LocationService:
    global _location
    if _location is None:
        _location = LocationService()
    return _location
