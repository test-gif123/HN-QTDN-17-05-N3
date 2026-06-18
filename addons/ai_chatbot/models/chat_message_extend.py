# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ChatMessageExtend(models.Model):
    _inherit = 'chat.message'

    is_ai_response = fields.Boolean(
        "AI Response",
        default=False,
        index=True,
        help="Tin nhan nay duoc gui boi AI Assistant.",
    )
    ai_intent = fields.Selection([
        ('question', 'Cau hoi'),
        ('summary', 'Tom tat'),
        ('task_creation', 'Tao cong viec'),
        ('warning', 'Canh bao'),
        ('suggestion', 'Goi y'),
        ('analytics', 'Thong ke'),
    ], string="AI Intent")
    ai_confidence = fields.Float("AI Confidence")
    ai_processing_time = fields.Float("Processing Time (s)")

    @api.model
    def _get_or_create_ai_employee(self):
        ai_user = self.env.ref('ai_chatbot.user_ai_assistant', raise_if_not_found=False)
        if not ai_user:
            ai_user = self.env['res.users'].sudo().search([('login', '=', 'ai_assistant')], limit=1)

        employee = self.env.ref('ai_chatbot.employee_ai_assistant', raise_if_not_found=False)
        if employee:
            return employee

        if ai_user:
            employee = self.env['nhan_vien'].sudo().search([('user_id', '=', ai_user.id)], limit=1)
            if employee:
                return employee

        employee = self.env['nhan_vien'].sudo().search([('ma_dinh_danh', '=', 'AI-BOT')], limit=1)
        if employee:
            if ai_user and not employee.user_id:
                employee.user_id = ai_user.id
            return employee

        return self.env['nhan_vien'].sudo().create({
            'ma_dinh_danh': 'AI-BOT',
            'ho': 'AI',
            'ten': 'Assistant',
            'email': 'ai_assistant@local',
            'user_id': ai_user.id if ai_user else False,
            'trang_thai': 'active',
        })

    @api.model
    def create_ai_response(self, room_id, content, intent=None, confidence=None, processing_time=None):
        ai_employee = self._get_or_create_ai_employee()
        return self.sudo().create({
            'room_id': room_id,
            'sender_id': ai_employee.id,
            'content': content,
            'message_type': 'text',
            'is_ai_response': True,
            'ai_intent': intent,
            'ai_confidence': confidence,
            'ai_processing_time': processing_time,
        })
