import os
import unittest
from unittest import mock

import send_email

DATA = '{"orders": [], "data_through": "2026-11-27", "equity": 100000, "metrics": {"total_return": 0}, "benchmark_metrics": {"total_return": 0}}'
CREDENTIALS = {"EMAIL_SENDER": "a@example.com", "EMAIL_PASSWORD": "x"}


@mock.patch("builtins.open", mock.mock_open(read_data=DATA))
class EmailTest(unittest.TestCase):
    def test_missing_credentials_fail(self):
        with mock.patch.dict(os.environ, {}, clear=True), self.assertRaises(SystemExit):
            send_email.send_email()

    def test_no_orders_sends_nothing(self):
        with mock.patch.dict(os.environ, CREDENTIALS), mock.patch("smtplib.SMTP_SSL") as smtp:
            send_email.send_email()
        smtp.assert_not_called()

    def test_test_mode_sends(self):
        with mock.patch.dict(os.environ, CREDENTIALS), mock.patch("smtplib.SMTP_SSL") as smtp:
            send_email.send_email(test=True)
        smtp.return_value.__enter__.return_value.sendmail.assert_called_once()

    def test_smtp_error_fails(self):
        with mock.patch.dict(os.environ, CREDENTIALS), \
                mock.patch("smtplib.SMTP_SSL", side_effect=OSError("rifiutato")), \
                self.assertRaises(SystemExit):
            send_email.send_email(test=True)
