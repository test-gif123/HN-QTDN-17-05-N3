# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, exceptions

_logger = logging.getLogger(__name__)


class ChatMessage(models.Model):
    _name = 'chat.message'
    _description = 'Tin nhan chat'
    _order = 'create_date desc'
    _rec_name = 'content'

    room_id = fields.Many2one('chat.room', string="Phong chat", required=True, ondelete='cascade', index=True)
    sender_id = fields.Many2one(
        'nhan_vien',
        string="Nguoi gui",
        required=True,
        default=lambda self: self._get_or_create_current_employee().id,
    )
    sender_user_id = fields.Many2one('res.users', string="User", related='sender_id.user_id', store=True)

    message_type = fields.Selection([
        ('text', 'Van ban'),
        ('file', 'File dinh kem'),
        ('image', 'Hinh anh'),
        ('notification', 'Thong bao he thong'),
    ], string="Loai tin nhan", default='text', required=True)
    content = fields.Text("Noi dung", required=True)
    attachment_ids = fields.Many2many(
        'ir.attachment',
        relation='chat_message_attachment_rel',
        column1='message_id',
        column2='attachment_id',
        string="File dinh kem",
    )
    attachment_count = fields.Integer("So file", compute='_compute_attachment_count')

    read_by_ids = fields.Many2many(
        'nhan_vien',
        relation='chat_message_read_rel',
        column1='message_id',
        column2='employee_id',
        string="Da doc boi",
    )
    read_count = fields.Integer("So nguoi da doc", compute='_compute_read_count')
    is_read_by_me = fields.Boolean("Toi da doc", compute='_compute_is_read_by_me')

    parent_id = fields.Many2one('chat.message', string="Tra loi tin nhan", ondelete='set null')
    reply_count = fields.Integer("So phan hoi", compute='_compute_reply_count')
    create_date = fields.Datetime("Thoi gian gui", readonly=True)
    reaction_ids = fields.One2many('chat.message.reaction', 'message_id', string="Reactions")

    @api.model
    def _get_or_create_current_employee(self):
        employee = self.env['nhan_vien'].sudo().search([('user_id', '=', self.env.user.id)], limit=1)
        if employee:
            return employee

        user = self.env.user
        if not user or user._is_public():
            return self.env['nhan_vien']

        display_name = (user.name or user.login or 'User').strip()
        parts = display_name.split()
        first_name = parts[-1] if parts else 'User'
        last_name = ' '.join(parts[:-1]) or 'Odoo'
        employee_code = 'USER-%s' % user.id

        employee = self.env['nhan_vien'].sudo().search([('ma_dinh_danh', '=', employee_code)], limit=1)
        if employee:
            if not employee.user_id:
                employee.user_id = user.id
            return employee

        return self.env['nhan_vien'].sudo().create({
            'ma_dinh_danh': employee_code,
            'ho': last_name,
            'ten': first_name,
            'email': user.email or user.login,
            'user_id': user.id,
            'trang_thai': 'active',
        })

    @api.depends('attachment_ids')
    def _compute_attachment_count(self):
        for message in self:
            message.attachment_count = len(message.attachment_ids)

    @api.depends('read_by_ids')
    def _compute_read_count(self):
        for message in self:
            message.read_count = len(message.read_by_ids)

    def _compute_is_read_by_me(self):
        current_employee = self._get_or_create_current_employee()
        for message in self:
            message.is_read_by_me = current_employee in message.read_by_ids if current_employee else False

    @api.depends('parent_id')
    def _compute_reply_count(self):
        for message in self:
            message.reply_count = self.search_count([('parent_id', '=', message.id)])

    @api.model
    def create(self, vals):
        if not vals.get('sender_id'):
            employee = self._get_or_create_current_employee()
            if employee:
                vals['sender_id'] = employee.id

        room = self.env['chat.room'].browse(vals.get('room_id'))
        if room and room.is_announcement_room:
            is_admin = (
                self.env.user.has_group('base.group_system') or
                self.env.user.has_group('base.group_erp_manager')
            )
            if not is_admin:
                raise exceptions.UserError(
                    'Phong nay chi danh cho thong bao tu Ban Quan Ly. '
                    'Ban khong co quyen gui tin nhan vao day.'
                )

        message = super().create(vals)
        if message.sender_id:
            message.read_by_ids = [(4, message.sender_id.id)]

        try:
            message._notify_new_message()
        except Exception as exc:
            _logger.warning('Khong the gui bus notification: %s', exc)

        try:
            message._send_notification()
        except Exception as exc:
            _logger.warning('Khong the gui thong bao chat: %s', exc)

        return message

    def _notify_new_message(self):
        self.ensure_one()
        message_data = {
            'id': self.id,
            'room_id': self.room_id.id,
            'sender_id': [self.sender_id.id, self.sender_id.name],
            'content': self.content,
            'message_type': self.message_type,
            'create_date': self.create_date.isoformat() if self.create_date else False,
            'is_read_by_me': False,
        }
        self.env['bus.bus']._sendone('chat_room_%s' % self.room_id.id, 'chat.message/new', message_data)

    def _send_notification(self):
        self.ensure_one()
        recipients = self.room_id.member_ids.filtered(lambda member: member != self.sender_id and member.user_id)
        notification_model = self.env['ir.model'].sudo().search([('model', '=', 'thong_bao.notification')], limit=1)
        if not recipients or not notification_model:
            return

        message_preview = (self.content or '')[:100] if self.message_type == 'text' else '[File dinh kem]'
        self.env['thong_bao.notification'].sudo().create({
            'name': 'Tin nhan moi tu %s' % self.sender_id.name,
            'message': (
                '<div style="font-family: Arial, sans-serif;">'
                '<h3>Tin nhan moi trong %s</h3>'
                '<p><strong>Tu:</strong> %s</p>'
                '<p><strong>Noi dung:</strong></p>'
                '<blockquote style="border-left: 3px solid #3498DB; padding-left: 10px; color: #555;">'
                '%s</blockquote></div>'
            ) % (self.room_id.name, self.sender_id.name, message_preview),
            'recipient_ids': [(6, 0, recipients.mapped('user_id').ids)],
            'notification_type': 'info',
            'priority': 'normal',
            'related_model': 'chat.room',
            'related_id': self.room_id.id,
            'icon': 'fa-comments',
            'state': 'sent',
        })

    def action_mark_as_read(self):
        current_employee = self._get_or_create_current_employee()
        if current_employee:
            for message in self:
                if current_employee not in message.read_by_ids:
                    message.read_by_ids = [(4, current_employee.id)]

    def action_reply(self):
        self.ensure_one()
        current_employee = self._get_or_create_current_employee()
        return {
            'name': 'Tra loi tin nhan',
            'type': 'ir.actions.act_window',
            'res_model': 'chat.message',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_room_id': self.room_id.id,
                'default_parent_id': self.id,
                'default_sender_id': current_employee.id if current_employee else False,
            },
        }


class ChatMessageReaction(models.Model):
    _name = 'chat.message.reaction'
    _description = 'Reaction tin nhan'
    _rec_name = 'emoji'

    message_id = fields.Many2one('chat.message', string="Tin nhan", required=True, ondelete='cascade')
    employee_id = fields.Many2one('nhan_vien', string="Nhan vien", required=True, ondelete='cascade')
    emoji = fields.Char("Emoji", required=True, size=10)
    create_date = fields.Datetime("Thoi gian", readonly=True)
