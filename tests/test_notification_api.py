import unittest
import os
import sys
import asyncio
from unittest.mock import MagicMock, patch

sys.path.append(os.getcwd())
from python.voice.notifications import PushNotificationService

class TestNotificationService(unittest.TestCase):
    def setUp(self):
        self.service = PushNotificationService()

    def test_send_alert_api_signature(self):
        """Verify send_alert exists and accepts the requested parameters."""
        
        async def run_test():
            # Mock notify to return a completed future
            future = asyncio.Future()
            future.set_result({})
            self.service.notify = MagicMock(return_value=future)

            await self.service.send_alert(
                user_id="admin_01", 
                payload={"event": "breach", "source": "IP_1.2.3.4"}, 
                priority="critical"
            )
            
            # Verify internal notify was called with critical urgency
            self.service.notify.assert_called_once()
            args, kwargs = self.service.notify.call_args
            self.assertEqual(kwargs['urgency'], 'critical')
            self.assertIn("SECURITY BREACH", kwargs['title'])
            
        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()