import unittest
import ssl
from unittest.mock import Mock, patch

from chatroom_client import (
    SERVER_CERTIFICATE,
    ChatClient,
    format_incoming,
    valid_message,
    valid_username,
)


class ChatroomClientTests(unittest.TestCase):
    def test_connect_wraps_socket_with_verified_tls_for_host(self):
        raw_socket = Mock()
        tls_socket = Mock()
        context = Mock()
        context.wrap_socket.return_value = tls_socket
        client = ChatClient("chat.example.com", 3500)

        with (
            patch("chatroom_client.socket.create_connection", return_value=raw_socket),
            patch(
                "chatroom_client.ssl.create_default_context",
                return_value=context,
            ) as create_context,
            patch("chatroom_client.threading.Thread") as thread,
        ):
            client.connect()

        create_context.assert_called_once_with(cadata=SERVER_CERTIFICATE)
        context.wrap_socket.assert_called_once_with(
            raw_socket,
            server_hostname="chat.example.com",
        )
        thread.return_value.start.assert_called_once_with()
        self.assertIs(client.socket, tls_socket)

    def test_connect_closes_raw_socket_when_tls_handshake_fails(self):
        raw_socket = Mock()
        context = Mock()
        context.wrap_socket.side_effect = ssl.SSLError("handshake failed")
        client = ChatClient("chat.example.com", 3500)

        with (
            patch("chatroom_client.socket.create_connection", return_value=raw_socket),
            patch("chatroom_client.ssl.create_default_context", return_value=context),
        ):
            with self.assertRaises(ssl.SSLError):
                client.connect()

        raw_socket.close.assert_called_once_with()
        self.assertIsNone(client.socket)

    def test_username_validation_matches_protocol(self):
        self.assertTrue(valid_username("Ada7"))
        self.assertFalse(valid_username(""))
        self.assertFalse(valid_username("abcdefghijklmnopq"))
        self.assertFalse(valid_username("Ada_7"))

    def test_message_validation_preserves_spaces_and_rejects_line_breaks(self):
        self.assertTrue(valid_message("hello  there"))
        self.assertTrue(valid_message(""))
        self.assertFalse(valid_message("line\nbreak"))
        self.assertFalse(valid_message("x" * 1001))

    def test_pushes_are_formatted_without_losing_message_spaces(self):
        self.assertEqual(
            format_incoming("PUBLIC Ada hello  there"),
            "[public] Ada: hello  there",
        )
        self.assertEqual(
            format_incoming("PRIVATE Ada "),
            "[private] Ada: ",
        )
        self.assertEqual(format_incoming("JOINED Ada"), "* Ada joined the chatroom")


if __name__ == "__main__":
    unittest.main()
