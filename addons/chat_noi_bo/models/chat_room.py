# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ChatRoom(models.Model):
    _name = 'chat.room'
    _description = 'Phong chat'
    _order = 'last_message_date desc, create_date desc'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char("Ten phong chat", required=True, tracking=True)
    description = fields.Text("Mo ta")
    room_type = fields.Selection([
        ('general', 'Chat chung'),
        ('department', 'Chat phong ban'),
        ('private', 'Chat rieng tu'),
        ('ai', 'AI Assistant'),
    ], string="Loai phong chat", default='general', required=True, tracking=True)
    is_announcement_room = fields.Boolean(
        "Phong thong bao",
        default=False,
        help="Neu bat, chi quan ly/admin moi gui duoc tin nhan.",
    )
    department_id = fields.Many2one(
        'phong_ban',
        string="Phong ban",
        ondelete='set null',
        help="Lien ket phong chat voi phong ban.",
    )

    member_ids = fields.Many2many(
        'nhan_vien',
        relation='chat_room_member_rel',
        column1='room_id',
        column2='employee_id',
        string="Thanh vien",
    )
    member_user_ids = fields.Many2many(
        'res.users',
        relation='chat_room_user_rel',
        column1='room_id',
        column2='user_id',
        string="Users",
        compute='_compute_member_users',
        store=True,
    )
    member_count = fields.Integer("So thanh vien", compute='_compute_member_count', store=True)
    created_by_id = fields.Many2one(
        'res.users',
        string="Nguoi tao",
        default=lambda self: self.env.user,
        readonly=True,
    )

    chat_message_ids = fields.One2many('chat.message', 'room_id', string="Tin nhan chat")
    message_count = fields.Integer("So tin nhan", compute='_compute_message_count', store=True)
    last_message_id = fields.Many2one(
        'chat.message',
        string="Tin nhan cuoi",
        compute='_compute_last_message',
        store=True,
    )
    last_message_date = fields.Datetime(
        "Thoi gian tin nhan cuoi",
        compute='_compute_last_message',
        store=True,
    )
    last_message_preview = fields.Char(
        "Xem truoc tin nhan",
        compute='_compute_last_message',
        store=True,
    )
    unread_count = fields.Integer("So tin nhan chua doc", compute='_compute_unread_count')

    active = fields.Boolean("Hoat dong", default=True)
    is_archived = fields.Boolean("Da luu tru", default=False)
    avatar = fields.Binary("Avatar phong chat")
    color = fields.Integer("Mau sac", default=0)

    @api.depends('member_ids', 'member_ids.user_id')
    def _compute_member_users(self):
        for room in self:
            users = room.member_ids.filtered(lambda employee: employee.user_id).mapped('user_id')
            room.member_user_ids = [(6, 0, users.ids)] if users else [(5, 0, 0)]

    @api.depends('member_ids')
    def _compute_member_count(self):
        for room in self:
            room.member_count = len(room.member_ids)

    @api.depends('chat_message_ids')
    def _compute_message_count(self):
        for room in self:
            room.message_count = len(room.chat_message_ids)

    @api.depends('chat_message_ids', 'chat_message_ids.create_date')
    def _compute_last_message(self):
        for room in self:
            last_msg = room.chat_message_ids.sorted('create_date', reverse=True)[:1]
            if not last_msg:
                room.last_message_id = False
                room.last_message_date = False
                room.last_message_preview = "Chua co tin nhan nao"
                continue

            room.last_message_id = last_msg.id
            room.last_message_date = last_msg.create_date
            sender_name = last_msg.sender_id.name or "He thong"
            if last_msg.message_type == 'text':
                content = last_msg.content or ''
                preview = content[:50] + '...' if len(content) > 50 else content
                room.last_message_preview = "%s: %s" % (sender_name, preview)
            else:
                room.last_message_preview = "%s: [File dinh kem]" % sender_name

    def _compute_unread_count(self):
        current_employee = self.env['nhan_vien'].search([('user_id', '=', self.env.user.id)], limit=1)
        for room in self:
            if not current_employee:
                room.unread_count = 0
                continue

            room.unread_count = self.env['chat.message'].search_count([
                ('room_id', '=', room.id),
                ('sender_id', '!=', current_employee.id),
                ('read_by_ids', 'not in', [current_employee.id]),
            ])

    @api.onchange('room_type')
    def _onchange_room_type(self):
        if self.room_type != 'department':
            self.department_id = False

    @api.onchange('department_id')
    def _onchange_department_id(self):
        if self.department_id:
            self.name = "Chat phong ban: %s" % self.department_id.name

    @api.model
    def get_accessible_rooms(self):
        current_employee = self.env['nhan_vien'].search([('user_id', '=', self.env.user.id)], limit=1)
        is_admin = (
            self.env.user.has_group('base.group_system') or
            self.env.user.has_group('base.group_erp_manager')
        )

        if is_admin:
            rooms = self.search([('active', '=', True)], order='last_message_date desc, create_date desc')
        elif current_employee:
            rooms = self.search([
                ('active', '=', True),
                ('member_ids', 'in', [current_employee.id]),
            ], order='last_message_date desc, create_date desc')
        else:
            rooms = self.browse([])

        return [{
            'id': room.id,
            'name': room.name,
            'room_type': room.room_type,
            'last_message_date': room.last_message_date.isoformat() if room.last_message_date else False,
            'unread_count': room.unread_count,
        } for room in rooms]

    def _get_current_employee(self):
        return self.env['nhan_vien'].search([('user_id', '=', self.env.user.id)], limit=1)

    def action_view_messages(self):
        self.ensure_one()
        current_employee = self._get_current_employee()
        return {
            'name': self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'chat.message',
            'view_mode': 'tree,form',
            'domain': [('room_id', '=', self.id)],
            'context': {
                'default_room_id': self.id,
                'default_sender_id': current_employee.id if current_employee else False,
            },
        }

    def action_send_message(self):
        self.ensure_one()
        current_employee = self._get_current_employee()
        return {
            'name': 'Gui tin nhan',
            'type': 'ir.actions.act_window',
            'res_model': 'chat.message',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_room_id': self.id,
                'default_sender_id': current_employee.id if current_employee else False,
            },
        }

    def action_archive_room(self):
        self.write({'is_archived': True, 'active': False})

    def action_unarchive_room(self):
        self.write({'is_archived': False, 'active': True})
