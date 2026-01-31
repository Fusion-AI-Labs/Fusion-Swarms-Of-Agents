
import unittest
from unittest.mock import MagicMock, patch
import asyncio
from python.helpers.messaging_gateway import TwilioSMSAdapter, GatewayResponse

class TestTwilioSMSAdapter(unittest.TestCase):
    def setUp(self):
        self.gateway = MagicMock()
        self.config = {
            "account_sid": "ACtest_sid",
            "auth_token": "test_token",
            "from_number": "+1234567890"
        }
        self.adapter = TwilioSMSAdapter(self.gateway, self.config)

    def test_initialization(self):
        self.assertEqual(self.adapter.channel_name, "sms")
        self.assertTrue(asyncio.run(self.adapter.start()))

    @patch('twilio.rest.Client')
    def test_send_message_call(self, mock_client_class):
        # Setup mock client
        mock_client = mock_client_class.return_value
        mock_message = MagicMock()
        mock_message.sid = "SM123"
        mock_client.messages.create.return_value = mock_message

        # Test send_message
        success = asyncio.run(self.adapter.send_message("+0987654321", "Hello World"))

        self.assertTrue(success)
        mock_client.messages.create.assert_called_once_with(
            body="Hello World",
            from_="+1234567890",
            to="+0987654321"
        )

    def test_get_status(self):
        asyncio.run(self.adapter.start())
        status = self.adapter.get_status()
        self.assertEqual(status["provider"], "Twilio")
        self.assertTrue(status["enabled"])

if __name__ == '__main__':
    unittest.main()
