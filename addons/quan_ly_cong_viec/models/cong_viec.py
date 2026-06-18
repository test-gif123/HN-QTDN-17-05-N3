# -*- coding: utf-8 -*-
from odoo import models, fields, api


class CongViec(models.Model):
    _name = 'cong_viec'
    _description = 'Công việc'
    _order = 'trang_thai, priority desc, ngay_ket_thuc, name'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # ── Thông tin cơ bản ─────────────────────────────────────────────────────
    name = fields.Char("Tên công việc", required=True, index=True, tracking=True)
    mo_ta = fields.Text("Mô tả chi tiết", tracking=True)
    ghi_chu = fields.Text("Ghi chú")

    # ── Phân công ────────────────────────────────────────────────────────────
    assigned_to_id = fields.Many2one(
        'nhan_vien', string="Người thực hiện",
        ondelete='set null', index=True, tracking=True
    )

    # ── Thời gian ────────────────────────────────────────────────────────────
    ngay_bat_dau = fields.Date("Ngày bắt đầu", tracking=True)
    ngay_ket_thuc = fields.Date("Ngày kết thúc dự kiến", required=True, tracking=True)
    ngay_hoan_thanh = fields.Date("Ngày hoàn thành thực tế", readonly=True)
    is_overdue = fields.Boolean(
        "Quá hạn", compute='_compute_is_overdue', search='_search_is_overdue',
        store=False
    )
    so_ngay_con_lai = fields.Integer("Ngày còn lại", compute='_compute_so_ngay_con_lai', store=False)

    # ── Trạng thái ───────────────────────────────────────────────────────────
    trang_thai = fields.Selection([
        ('todo', 'Chưa bắt đầu'),
        ('in_progress', 'Đang thực hiện'),
        ('review', 'Đang đánh giá'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Hủy'),
        ('blocked', 'Bị chặn'),
    ], string="Trạng thái", default='todo', index=True, tracking=True)

    # ── Ưu tiên ──────────────────────────────────────────────────────────────
    priority = fields.Selection([
        ('low', 'Thấp'),
        ('medium', 'Trung bình'),
        ('high', 'Cao'),
        ('critical', 'Khẩn cấp'),
    ], string="Mức độ ưu tiên", default='medium', index=True, tracking=True)

    # ── Computed ─────────────────────────────────────────────────────────────

    @api.depends('ngay_ket_thuc', 'trang_thai')
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.is_overdue = (
                rec.ngay_ket_thuc and
                rec.ngay_ket_thuc < today and
                rec.trang_thai not in ('done', 'cancelled')
            )

    def _search_is_overdue(self, operator, value):
        today = fields.Date.context_today(self)
        done_domain = [('trang_thai', 'in', ['done', 'cancelled'])]
        overdue_domain = [
            ('ngay_ket_thuc', '<', today),
            ('trang_thai', 'not in', ['done', 'cancelled']),
        ]
        not_overdue_domain = [
            '|', '|',
            ('ngay_ket_thuc', '=', False),
            ('ngay_ket_thuc', '>=', today),
            done_domain[0],
        ]

        if operator == '=':
            return overdue_domain if value else not_overdue_domain
        if operator == '!=':
            return not_overdue_domain if value else overdue_domain
        return []

    @api.depends('ngay_ket_thuc', 'trang_thai')
    def _compute_so_ngay_con_lai(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.ngay_ket_thuc and rec.trang_thai not in ('done', 'cancelled'):
                rec.so_ngay_con_lai = (rec.ngay_ket_thuc - today).days
            else:
                rec.so_ngay_con_lai = 0

    # ── Actions ──────────────────────────────────────────────────────────────

    def action_start(self):
        """Bắt đầu công việc"""
        for record in self:
            record.trang_thai = 'in_progress'
            if not record.ngay_bat_dau:
                record.ngay_bat_dau = fields.Date.today()
            record.message_post(body="🚀 Công việc đã được bắt đầu")

    def action_review(self):
        """Gửi đánh giá"""
        for record in self:
            record.trang_thai = 'review'
            record.message_post(body="🔍 Công việc đã được gửi để đánh giá")

    def action_done(self):
        """Hoàn thành công việc"""
        for record in self:
            record.trang_thai = 'done'
            record.ngay_hoan_thanh = fields.Date.today()
            record.message_post(body="✅ Công việc đã hoàn thành!")

    def action_cancel(self):
        """Hủy công việc"""
        for record in self:
            record.trang_thai = 'cancelled'
            record.message_post(body="❌ Công việc đã bị hủy")

    def action_block(self):
        """Đánh dấu bị chặn"""
        for record in self:
            record.trang_thai = 'blocked'
            record.message_post(body="🚫 Công việc bị chặn, cần xử lý")

    def action_reopen(self):
        """Mở lại công việc"""
        for record in self:
            record.trang_thai = 'todo'
            record.ngay_hoan_thanh = False
            record.message_post(body="↩️ Công việc đã được mở lại")
