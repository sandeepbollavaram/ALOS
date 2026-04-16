"""ALOS — Chat Handler
General conversation — passes straight to the LLM engine.
This is the default handler for the 'chat' intent.
"""
from core.handlers.base_handler import BaseHandler, HandlerResult


class ChatHandler(BaseHandler):
    NAME = "chat"

    def handle(self, user_message: str, intent) -> HandlerResult:
        response = self.engine.chat(user_message, intent=intent.intent if intent else None)
        return HandlerResult(response=response, handler=self.NAME)
