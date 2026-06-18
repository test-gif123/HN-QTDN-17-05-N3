# -*- coding: utf-8 -*-
import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class AIChatbotController(http.Controller):

    def _current_employee(self):
        return request.env['chat.message']._get_or_create_current_employee()

    @http.route('/ai_chatbot/process_message', type='json', auth='user', methods=['POST'])
    def process_message(self, room_id, message, **kwargs):
        try:
            message = message or ''
            if not message.lower().strip().startswith('@ai'):
                return {'success': False, 'error': 'Tin nhan AI phai bat dau bang @ai.'}

            current_employee = self._current_employee()
            if not current_employee:
                return {'success': False, 'error': 'Khong xac dinh duoc nhan vien hien tai.'}

            user_message = request.env['chat.message'].create({
                'room_id': room_id,
                'sender_id': current_employee.id,
                'content': message,
                'message_type': 'text',
            })

            result = request.env['ai.chatbot.processor'].process_message(
                room_id=room_id,
                message_content=message,
                sender_id=current_employee.id,
            )

            if not result.get('success'):
                return result

            ai_message = request.env['chat.message'].create_ai_response(
                room_id=room_id,
                content=result['message'],
                intent=result.get('intent'),
                confidence=result.get('confidence'),
                processing_time=result.get('processing_time'),
            )
            return {
                'success': True,
                'user_message_id': user_message.id,
                'ai_message_id': ai_message.id,
                'message': result['message'],
                'intent': result.get('intent'),
                'confidence': result.get('confidence'),
            }
        except Exception as exc:
            _logger.error('Error in process_message: %s', exc, exc_info=True)
            return {'success': False, 'error': str(exc)}

    @http.route('/ai_chatbot/get_messages', type='json', auth='user', methods=['POST'])
    def get_messages(self, room_id, limit=50, **kwargs):
        try:
            messages = request.env['chat.message'].search([
                ('room_id', '=', room_id),
            ], order='create_date asc', limit=limit)
            return {
                'success': True,
                'messages': [{
                    'id': msg.id,
                    'sender_id': msg.sender_id.id if msg.sender_id else False,
                    'sender_name': msg.sender_id.name if msg.sender_id else 'AI Assistant',
                    'content': msg.content,
                    'is_ai_response': msg.is_ai_response,
                    'create_date': msg.create_date.isoformat() if msg.create_date else False,
                    'message_type': msg.message_type,
                } for msg in messages],
            }
        except Exception as exc:
            _logger.error('Error in get_messages: %s', exc, exc_info=True)
            return {'success': False, 'error': str(exc), 'messages': []}

    @http.route('/ai_chatbot/send_message', type='json', auth='user', methods=['POST'])
    def send_message(self, room_id, message, **kwargs):
        try:
            message = message or ''
            if message.lower().strip().startswith('@ai'):
                return self.process_message(room_id, message)

            current_employee = self._current_employee()
            if not current_employee:
                return {'success': False, 'error': 'Khong xac dinh duoc nhan vien hien tai.'}

            user_message = request.env['chat.message'].create({
                'room_id': room_id,
                'sender_id': current_employee.id,
                'content': message,
                'message_type': 'text',
            })
            return {'success': True, 'message_id': user_message.id}
        except Exception as exc:
            _logger.error('Error in send_message: %s', exc, exc_info=True)
            return {'success': False, 'error': str(exc)}
