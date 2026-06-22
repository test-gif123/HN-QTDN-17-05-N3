# -*- coding: utf-8 -*-
import re

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class DuAn(models.Model):
    _name = 'du_an'
    _description = 'Dự án'
    _order = 'ngay_bat_dau desc, name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    # ── Thông tin cơ bản ─────────────────────────────────────────────────────
    name = fields.Char("Tên dự án", required=True, index=True, tracking=True)
    mo_ta = fields.Text("Mô tả", tracking=True)
    mau_sac = fields.Char("Màu sắc (hex)", default="#875A7B")

    # ── Lịch trình ───────────────────────────────────────────────────────────
    ngay_bat_dau = fields.Date("Ngày bắt đầu", required=True, tracking=True)
    ngay_ket_thuc = fields.Date("Ngày kết thúc dự kiến", required=True, tracking=True)
    is_overdue = fields.Boolean(
        "Quá hạn", compute='_compute_is_overdue', search='_search_is_overdue',
        store=False
    )
    so_ngay_con_lai = fields.Integer("Ngày còn lại", compute='_compute_so_ngay_con_lai', store=False)
    tien_do = fields.Integer("Tiến độ (%)", compute='_compute_tien_do', store=False)

    # ── Quản lý ──────────────────────────────────────────────────────────────
    quan_ly_id = fields.Many2one(
        'nhan_vien', string="Quản lý dự án",
        ondelete='restrict', required=True, tracking=True, index=True
    )

    # ── Trạng thái ───────────────────────────────────────────────────────────
    trang_thai = fields.Selection([
        ('draft', 'Nháp'),
        ('planning', 'Lập kế hoạch'),
        ('in_progress', 'Đang thực hiện'),
        ('review', 'Đang đánh giá'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Hủy'),
    ], string="Trạng thái", default='draft', index=True, tracking=True)

    # ── Thống kê công việc ───────────────────────────────────────────────────
    so_cong_viec = fields.Integer(
        "Tổng công việc", compute='_compute_stats', store=False
    )
    so_cong_viec_hoan_thanh = fields.Integer(
        "Hoàn thành", compute='_compute_stats', store=False
    )
    so_cong_viec_dang_lam = fields.Integer(
        "Đang thực hiện", compute='_compute_stats', store=False
    )
    so_cong_viec_chua_lam = fields.Integer(
        "Chưa bắt đầu", compute='_compute_stats', store=False
    )

    @api.constrains('ngay_bat_dau', 'ngay_ket_thuc')
    def _check_dates(self):
        for rec in self:
            if rec.ngay_bat_dau and rec.ngay_ket_thuc and rec.ngay_bat_dau > rec.ngay_ket_thuc:
                raise ValidationError("Ngày bắt đầu dự án không được lớn hơn ngày kết thúc.")

    @api.constrains('mau_sac')
    def _check_mau_sac(self):
        for rec in self:
            if rec.mau_sac and not re.match(r'^#[0-9a-fA-F]{6}$', rec.mau_sac):
                raise ValidationError("Màu sắc dự án phải có dạng mã hex, ví dụ #875A7B.")

    # ── Computed ─────────────────────────────────────────────────────────────

    @api.depends()
    def _compute_stats(self):
        """Thống kê công việc theo trạng thái"""
        for record in self:
            try:
                cong_viecs = self.env['cong_viec'].search([('du_an_id', '=', record.id)])
                record.so_cong_viec = len(cong_viecs)
                record.so_cong_viec_hoan_thanh = len(cong_viecs.filtered(lambda c: c.trang_thai == 'done'))
                record.so_cong_viec_dang_lam = len(cong_viecs.filtered(lambda c: c.trang_thai == 'in_progress'))
                record.so_cong_viec_chua_lam = len(cong_viecs.filtered(lambda c: c.trang_thai == 'todo'))
            except Exception:
                record.so_cong_viec = 0
                record.so_cong_viec_hoan_thanh = 0
                record.so_cong_viec_dang_lam = 0
                record.so_cong_viec_chua_lam = 0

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

    @api.depends()
    def _compute_tien_do(self):
        for rec in self:
            try:
                total = self.env['cong_viec'].search_count([('du_an_id', '=', rec.id)])
                done = self.env['cong_viec'].search_count([
                    ('du_an_id', '=', rec.id), ('trang_thai', '=', 'done')
                ])
                rec.tien_do = int((done / total) * 100) if total else 0
            except Exception:
                rec.tien_do = 0

    # ── Actions ──────────────────────────────────────────────────────────────

    def action_planning(self):
        for record in self:
            record.trang_thai = 'planning'
            record.message_post(body="✏️ Dự án bắt đầu lập kế hoạch")

    def action_start(self):
        for record in self:
            record.trang_thai = 'in_progress'
            record.message_post(body="🚀 Dự án đã được bắt đầu thực hiện")

    def action_review(self):
        for record in self:
            record.trang_thai = 'review'
            record.message_post(body="🔍 Dự án đang chờ đánh giá")

    def action_complete(self):
        for record in self:
            record.trang_thai = 'done'
            record.message_post(body="✅ Dự án đã hoàn thành!")

    def action_cancel(self):
        for record in self:
            record.trang_thai = 'cancelled'
            record.message_post(body="❌ Dự án đã bị hủy")

    def action_draft(self):
        for record in self:
            record.trang_thai = 'draft'
            record.message_post(body="↩️ Dự án đã được chuyển về Nháp")

    def action_view_cong_viec(self):
        """Stub — được override bởi quan_ly_cong_viec nếu đã cài"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Công việc - %s' % self.name,
            'res_model': 'cong_viec',
            'view_mode': 'kanban,tree,form,calendar',
            'domain': [('du_an_id', '=', self.id)],
            'context': {
                'default_du_an_id': self.id,
                'search_default_du_an_id': self.id,
            },
        }
