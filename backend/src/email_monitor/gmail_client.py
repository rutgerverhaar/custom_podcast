"""Gmail IMAP client for fetching emails."""

import re
from datetime import datetime
from dataclasses import dataclass
from typing import Optional
from email.utils import parseaddr
from html import unescape
from imap_tools import MailBox, AND
from loguru import logger


@dataclass
class Email:
    """Email data structure.

    Attributes:
        message_id: Unique email identifier (RFC Message-ID or UID fallback)
        sender: Email address of sender (display name removed)
        subject: Email subject line
        received_date: When email was received (timezone-aware)
        body_preview: First 300 chars of email body (HTML tags stripped)
    """

    message_id: str
    sender: str
    subject: str
    received_date: datetime
    body_preview: str


class GmailClient:
    """Client for accessing Gmail via IMAP."""

    def __init__(
        self,
        email_address: str,
        email_password: str,
        imap_server: str = "imap.gmail.com",
        imap_port: int = 993,
    ):
        """Initialize Gmail IMAP client.

        Args:
            email_address: Gmail address
            email_password: Gmail app password (16 chars)
            imap_server: IMAP server address
            imap_port: IMAP SSL port

        Example:
            >>> client = GmailClient(
            ...     email_address="user@gmail.com",
            ...     email_password="abcdefghijklmnop"
            ... )
        """
        self.email_address = email_address
        self.email_password = email_password
        self.imap_server = imap_server
        self.imap_port = imap_port

    def test_connection(self) -> bool:
        """Test IMAP connection and authentication.

        Returns:
            True if connection successful, False otherwise

        Example:
            >>> client = GmailClient(...)
            >>> if client.test_connection():
            ...     print("Connected!")
        """
        try:
            with MailBox(self.imap_server, self.imap_port).login(
                self.email_address, self.email_password
            ) as mailbox:
                # Just check if we can access inbox
                mailbox.folder.set("INBOX")
                logger.info(f"Successfully connected to {self.email_address}")
                return True
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False

    def get_emails_since(
        self,
        since_timestamp: Optional[datetime] = None,
        max_results: int = 5,
    ) -> list[Email]:
        """Fetch emails from inbox since a specific timestamp.

        Args:
            since_timestamp: Only fetch emails after this time (None = all recent)
            max_results: Maximum number of emails to retrieve

        Returns:
            List of Email objects ordered by received_date DESC

        Example:
            >>> from datetime import datetime
            >>> client = GmailClient(...)
            >>> emails = client.get_emails_since(
            ...     since_timestamp=datetime(2026, 1, 31, 12, 0, 0),
            ...     max_results=10
            ... )
            >>> for email in emails:
            ...     print(f"{email.sender}: {email.subject}")
        """
        try:
            with MailBox(self.imap_server, self.imap_port).login(
                self.email_address, self.email_password
            ) as mailbox:
                mailbox.folder.set("INBOX")

                # Build search criteria
                if since_timestamp:
                    # imap_tools uses date (not datetime), so we need to convert
                    # IMAP SINCE is "on or after" this date
                    search_criteria = AND(date_gte=since_timestamp.date())
                    logger.info(f"Fetching emails since {since_timestamp}")

                    # Fetch messages with filter
                    messages = list(mailbox.fetch(
                        criteria=search_criteria,
                        limit=max_results,
                        reverse=True,  # Most recent first
                    ))
                else:
                    # Fetch all emails (no filter - use None for criteria)
                    logger.info("Fetching recent emails (no timestamp filter)")

                    # Fetch messages without criteria
                    messages = list(mailbox.fetch(
                        limit=max_results,
                        reverse=True,  # Most recent first
                    ))

                if not messages:
                    logger.info("No emails found")
                    return []

                # Convert to Email objects
                emails = []
                for msg in messages:
                    try:
                        # Extract sender email address (not display name)
                        # parseaddr handles "Name <email@domain.com>" or "email@domain.com"
                        _, sender_email = parseaddr(msg.from_ if msg.from_ else "")
                        sender = sender_email if sender_email else "unknown@unknown.com"

                        # Get RFC Message-ID (globally unique) with UID fallback
                        rfc_message_id = msg.headers.get('Message-ID')
                        message_id = rfc_message_id[0] if rfc_message_id else f"uid-{msg.uid}"

                        # Get body preview (first 300 chars of text)
                        body_preview = ""
                        if msg.text:
                            body_preview = msg.text[:300]
                        elif msg.html:
                            # Strip HTML tags and decode entities
                            text = re.sub(r'<[^>]+>', '', msg.html)
                            text = unescape(text)  # Convert &nbsp;, &amp;, etc.
                            body_preview = text[:300]

                        email = Email(
                            message_id=message_id,
                            sender=sender,
                            subject=msg.subject or "(no subject)",
                            received_date=msg.date,
                            body_preview=body_preview.strip(),
                        )
                        emails.append(email)
                    except Exception as e:
                        logger.warning(f"Failed to parse email: {e}")
                        continue

                logger.info(f"Retrieved {len(emails)} emails")
                return emails

        except Exception as e:
            logger.error(f"Failed to fetch emails: {e}")
            raise
    
    def get_full_email_body(self, message_id: str, search_limit: int = 1000) -> Optional[str]:
        """Fetch complete email body for a specific message.
        
        Args:
            message_id: RFC Message-ID or UID (e.g., "<abc@mail.gmail.com>" or "uid-123")
            search_limit: For RFC Message-ID lookups, how many recent emails to search
            
        Returns:
            Full email body text (HTML tags stripped) or None if not found
            
        Note:
            RFC Message-ID search is limited to the most recent `search_limit` emails.
            If the target email is older, it may not be found. For better performance
            with known emails, use UID-based message_id ("uid-123").
            
        Raises:
            ValueError: If message_id format is invalid
            Exception: For IMAP connection or authentication errors
            
        Example:
            >>> client = GmailClient(...)
            >>> body = client.get_full_email_body("<abc@mail.gmail.com>")
            >>> print(body[:100])
        """
        try:
            with MailBox(self.imap_server, self.imap_port).login(
                self.email_address, self.email_password
            ) as mailbox:
                mailbox.folder.set("INBOX")
                
                # Determine if message_id is RFC Message-ID or UID
                if message_id.startswith("uid-"):
                    # UID-based lookup with validation
                    uid_str = message_id.replace("uid-", "")
                    try:
                        uid = int(uid_str)
                        if uid <= 0:
                            raise ValueError("UID must be positive")
                    except ValueError as e:
                        raise ValueError(f"Invalid UID format in message_id '{message_id}': {e}")
                    
                    messages = list(mailbox.fetch(AND(uid=uid)))
                else:
                    # RFC Message-ID lookup (search recent messages)
                    # imap_tools doesn't have direct Message-ID search, so fetch and filter
                    # This is less efficient but works for all cases
                    messages = []
                    for msg in mailbox.fetch(limit=search_limit, reverse=True):
                        rfc_id = msg.headers.get('Message-ID')
                        
                        # Handle both string and list returns from headers.get()
                        rfc_id_value = rfc_id[0] if isinstance(rfc_id, (list, tuple)) and rfc_id else rfc_id
                        
                        if rfc_id_value and rfc_id_value == message_id:
                            messages.append(msg)
                            break
                
                if not messages:
                    logger.warning(f"Email not found: {message_id}")
                    return None
                
                msg = messages[0]
                
                # Get full body (prefer text, fallback to HTML with tag stripping)
                full_body = ""
                if msg.text:
                    full_body = msg.text
                elif msg.html:
                    # Strip HTML tags and decode entities
                    text = re.sub(r'<[^>]+>', '', msg.html)
                    full_body = unescape(text)
                
                logger.info(f"Retrieved full body for {message_id} ({len(full_body)} chars)")
                return full_body.strip()
                
        except ValueError:
            # Re-raise validation errors
            raise
        except Exception as e:
            logger.error(f"Failed to fetch full email body: {e}")
            raise
