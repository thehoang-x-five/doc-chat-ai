"""SMTP transport contracts; no real inbox or credential is used here."""

import smtplib
import asyncio
import hashlib
import threading
from email import message_from_string
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core import email as email_module


@pytest.fixture(autouse=True)
def synthetic_smtp_settings(monkeypatch):
    monkeypatch.setattr(email_module, "settings", SimpleNamespace(
        smtp_host="smtp.example.test", smtp_port=587, smtp_user="fixture-user",
        smtp_password="fixture-password", smtp_from="sender@example.test",
        smtp_display_name="TheDocAI", smtp_enable_ssl=True, smtp_timeout_seconds=15.0,
        otp_expire_minutes=5,
    ))


@pytest.mark.parametrize("host,password,expected", [
    ("smtp.gmail.com", "abcd efgh ijkl mnop", "abcdefghijklmnop"),
    ("smtp.example.test", "abcd efgh ijkl mnop", "abcd efgh ijkl mnop"),
    ("smtp.gmail.com", "another password", "another password"),
])
def test_only_gmail_display_group_separators_are_removed(monkeypatch, host, password, expected):
    monkeypatch.setattr(email_module.settings, "smtp_host", host)
    monkeypatch.setattr(email_module.settings, "smtp_password", password)
    assert email_module.EmailService().password == expected


@pytest.mark.parametrize("port,implicit", [(587, False), (465, True)])
def test_smtp_transport_tls_and_timeout(monkeypatch, port, implicit):
    client = MagicMock()
    plain, secure = MagicMock(return_value=client), MagicMock(return_value=client)
    monkeypatch.setattr(email_module.smtplib, "SMTP", plain)
    monkeypatch.setattr(email_module.smtplib, "SMTP_SSL", secure)
    service = email_module.EmailService()
    service.port, service.enable_ssl, service.user = port, True, "fixture-user"
    assert service._create_connection() is client
    factory = secure if implicit else plain
    assert factory.call_args.kwargs["timeout"] == service.timeout
    assert client.starttls.call_count == (0 if implicit else 1)
    assert client.ehlo.call_count == (1 if implicit else 2)
    client.login.assert_called_once_with(service.user, service.password)


def test_connection_is_closed_on_auth_failure(monkeypatch):
    client = MagicMock()
    client.login.side_effect = smtplib.SMTPAuthenticationError(535, b"fixture rejected")
    monkeypatch.setattr(email_module.smtplib, "SMTP", MagicMock(return_value=client))
    service = email_module.EmailService()
    service.port, service.enable_ssl, service.user = 587, True, "fixture-user"
    with pytest.raises(smtplib.SMTPAuthenticationError):
        service._create_connection()
    client.close.assert_called_once()


def test_smtp_headers_utf8_and_quit_failure_do_not_report_false_negative(monkeypatch):
    service, client = email_module.EmailService(), MagicMock()
    client.sendmail.return_value = {}
    client.quit.side_effect = smtplib.SMTPServerDisconnected("fixture disconnected after acceptance")
    monkeypatch.setattr(service, "_create_connection", lambda: client)
    assert service.send_email("recipient@example.test", "Verification", "<p>hello</p>", "hello")
    message = message_from_string(client.sendmail.call_args.args[2])
    assert message["Message-ID"] and message["Date"]
    assert all(part.get_content_charset() == "utf-8" for part in message.get_payload())
    client.close.assert_called_once()


def test_refused_recipient_is_failure_and_logs_hide_pii(monkeypatch, caplog):
    service, client = email_module.EmailService(), MagicMock()
    client.sendmail.return_value = {"recipient@example.test": (550, b"rejected")}
    monkeypatch.setattr(service, "_create_connection", lambda: client)
    assert not service.send_email("recipient@example.test", "Verification", "hello")
    assert "recipient@example.test" not in caplog.text
    client.quit.assert_called_once()


def test_smtp_exception_log_does_not_expose_password_or_recipient(monkeypatch, caplog):
    service = email_module.EmailService()
    monkeypatch.setattr(service, "_create_connection", MagicMock(side_effect=RuntimeError("private-fixture-password recipient@example.test")))
    assert not service.send_email("recipient@example.test", "Verification", "hello")
    assert "private-fixture-password" not in caplog.text
    assert "recipient@example.test" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel_first", [False, True])
@pytest.mark.parametrize("send_ok", [False, True])
async def test_concurrent_otp_delivery_does_not_report_sent_early(monkeypatch, redis_client, cancel_first, send_ok):
    from app.services.auth import auth_service as auth_module

    service = auth_module.AuthService(None, redis_client)
    address = f"smtp-contract-{uuid4()}@example.test"
    started, finish = threading.Event(), threading.Event()

    def send(*_args):
        started.set()
        return finish.wait(timeout=5) and send_ok

    monkeypatch.setattr(auth_module.email_service, "send_otp_email", send)
    first = asyncio.create_task(service.request_otp(address, "email_verify"))
    try:
        assert await asyncio.to_thread(started.wait, 3)
        if cancel_first:
            first.cancel()
            await asyncio.sleep(0)
        for intent in ("email_verify", "password_change"):
            with pytest.raises(auth_module.OTPCooldownError, match="in progress"):
                await service.request_otp(address, intent)
        finish.set()
        if cancel_first:
            with pytest.raises(asyncio.CancelledError):
                await first
        elif send_ok:
            assert (await first)["already_sent"] is False
        else:
            with pytest.raises(auth_module.AuthServiceError, match="OTP"):
                await first
        if send_ok:
            assert (await service.request_otp(address, "email_verify"))["already_sent"] is True
        else:
            assert await redis_client.exists(service._otp_key(address, "email_verify")) == 0
            assert await redis_client.exists(service._otp_email_cooldown_key(address)) == 0
    finally:
        finish.set()
        await asyncio.gather(first, return_exceptions=True)
        keys = [service._otp_key(address, "email_verify"), service._otp_attempts_key(address, "email_verify"),
                service._otp_cooldown_key(address, "email_verify"), service._otp_verified_key(address, "email_verify"),
                service._otp_email_cooldown_key(address),
                "otp_delivery_lock:" + hashlib.sha256(address.encode()).hexdigest()]
        await redis_client.delete(*keys)
