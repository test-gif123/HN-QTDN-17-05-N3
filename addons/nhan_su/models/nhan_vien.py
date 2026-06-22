# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date


class PhongBan(models.Model):
    _name = 'phong_ban'
    _description = 'Phòng ban'
    _order = 'name'
    _inherit = ['mail.thread']

    name = fields.Char("Tên phòng ban", required=True, tracking=True)
    mo_ta = fields.Text("Mô tả")
    truong_phong_id = fields.Many2one('nhan_vien', string="Trưởng phòng")
    so_nhan_vien = fields.Integer("Số nhân viên", compute='_compute_so_nhan_vien')

    @api.depends()
    def _compute_so_nhan_vien(self):
        for rec in self:
            rec.so_nhan_vien = self.env['nhan_vien'].search_count([
                ('phong_ban_id', '=', rec.id), ('trang_thai', '=', 'active')
            ])

    def action_view_nhan_vien(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nhân viên - %s' % self.name,
            'res_model': 'nhan_vien',
            'view_mode': 'kanban,tree,form',
            'domain': [('phong_ban_id', '=', self.id)],
            'context': {'default_phong_ban_id': self.id},
        }


class ChucVu(models.Model):
    _name = 'chuc_vu'
    _description = 'Chức vụ'
    _order = 'name'

    name = fields.Char("Tên chức vụ", required=True)
    mo_ta = fields.Text("Mô tả")
    cap_bac = fields.Selection([
        ('nhan_vien', 'Nhân viên'),
        ('truong_nhom', 'Trưởng nhóm'),
        ('truong_phong', 'Trưởng phòng'),
        ('giam_doc', 'Giám đốc'),
    ], string="Cấp bậc", default='nhan_vien')


class NhanVien(models.Model):
    _name = 'nhan_vien'
    _description = 'Nhân viên'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    # Định danh
    ma_dinh_danh = fields.Char("Mã nhân viên", required=True, copy=False, index=True, tracking=True)
    ho = fields.Char("Họ", required=True, tracking=True)
    ten = fields.Char("Tên", required=True, tracking=True)
    name = fields.Char("Họ và tên", compute="_compute_name", store=True, index=True)

    # Hình ảnh
    image = fields.Image("Ảnh đại diện", max_width=1024, max_height=1024)
    image_small = fields.Image("Ảnh nhỏ", related='image', max_width=64, max_height=64, store=False)

    # Thông tin cá nhân
    ngay_sinh = fields.Date("Ngày sinh", tracking=True)
    tuoi = fields.Integer("Tuổi", compute='_compute_tuoi', store=False)
    gioi_tinh = fields.Selection([
        ('male', 'Nam'),
        ('female', 'Nữ'),
        ('other', 'Khác'),
    ], string="Giới tính", tracking=True)
    que_quan = fields.Char("Quê quán")
    dia_chi = fields.Text("Địa chỉ")
    cmnd = fields.Char("CMND/CCCD")

    # Liên lạc
    email = fields.Char("Email", tracking=True)
    so_dien_thoai = fields.Char("Số điện thoại", tracking=True)

    # Công việc
    phong_ban_id = fields.Many2one('phong_ban', string="Phòng ban", tracking=True, index=True)
    chuc_vu_id = fields.Many2one('chuc_vu', string="Chức vụ", tracking=True)
    nguoi_quan_ly_id = fields.Many2one('nhan_vien', string="Quản lý trực tiếp", tracking=True)
    luong = fields.Float("Lương cơ bản", digits=(16, 0), tracking=True)
    currency_id = fields.Many2one(
        'res.currency', string="Tiền tệ",
        default=lambda self: self.env.company.currency_id, readonly=True
    )
    ngay_vao_lam = fields.Date("Ngày vào làm", tracking=True)
    so_nam_kinh_nghiem = fields.Integer("Số năm kinh nghiệm", compute='_compute_kinh_nghiem', store=False)

    # Trạng thái
    trang_thai = fields.Selection([
        ('active', 'Đang làm việc'),
        ('probation', 'Thử việc'),
        ('maternity', 'Nghỉ thai sản'),
        ('inactive', 'Nghỉ việc'),
    ], string="Trạng thái", default='active', index=True, tracking=True)

    # Hệ thống
    user_id = fields.Many2one('res.users', string="Tài khoản hệ thống", tracking=True)
    ghi_chu = fields.Text("Ghi chú")

    # Smart buttons - đếm dự án / công việc
    so_du_an = fields.Integer("Số dự án quản lý", compute='_compute_so_du_an')
    so_cong_viec = fields.Integer("Số công việc", compute='_compute_so_cong_viec')

    _sql_constraints = [
        ('ma_dinh_danh_unique', 'unique(ma_dinh_danh)', 'Mã nhân viên không được trùng.'),
        ('cmnd_unique', 'unique(cmnd)', 'CMND/CCCD không được trùng.'),
    ]

    @api.constrains('ngay_sinh')
    def _check_ngay_sinh(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.ngay_sinh and rec.ngay_sinh >= today:
                raise ValidationError("Ngày sinh phải nhỏ hơn ngày hiện tại.")

    @api.constrains('ngay_vao_lam')
    def _check_ngay_vao_lam(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.ngay_vao_lam and rec.ngay_vao_lam > today:
                raise ValidationError("Ngày vào làm không được lớn hơn ngày hiện tại.")

    @api.constrains('email')
    def _check_email(self):
        for rec in self:
            if rec.email and '@' not in rec.email:
                raise ValidationError("Email nhân viên không hợp lệ.")

    @api.depends('ho', 'ten')
    def _compute_name(self):
        for record in self:
            record.name = " ".join(filter(None, [record.ho, record.ten]))

    @api.depends('ngay_sinh')
    def _compute_tuoi(self):
        today = date.today()
        for rec in self:
            if rec.ngay_sinh:
                rec.tuoi = today.year - rec.ngay_sinh.year - (
                    (today.month, today.day) < (rec.ngay_sinh.month, rec.ngay_sinh.day)
                )
            else:
                rec.tuoi = 0

    @api.depends('ngay_vao_lam')
    def _compute_kinh_nghiem(self):
        today = date.today()
        for rec in self:
            if rec.ngay_vao_lam:
                rec.so_nam_kinh_nghiem = today.year - rec.ngay_vao_lam.year
            else:
                rec.so_nam_kinh_nghiem = 0

    @api.depends()
    def _compute_so_du_an(self):
        for rec in self:
            try:
                rec.so_du_an = self.env['du_an'].search_count([('quan_ly_id', '=', rec.id)])
            except Exception:
                rec.so_du_an = 0

    @api.depends()
    def _compute_so_cong_viec(self):
        for rec in self:
            try:
                rec.so_cong_viec = self.env['cong_viec'].search_count([
                    ('assigned_to_id', '=', rec.id),
                    ('trang_thai', 'not in', ['done', 'cancelled'])
                ])
            except Exception:
                rec.so_cong_viec = 0

    def action_view_du_an(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Dự án quản lý bởi %s' % self.name,
            'res_model': 'du_an',
            'view_mode': 'kanban,tree,form',
            'domain': [('quan_ly_id', '=', self.id)],
            'context': {'default_quan_ly_id': self.id},
        }

    def action_view_cong_viec(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Công việc của %s' % self.name,
            'res_model': 'cong_viec',
            'view_mode': 'kanban,tree,form,calendar',
            'domain': [('assigned_to_id', '=', self.id)],
            'context': {'default_assigned_to_id': self.id},
        }

    def action_create_user(self):
        for rec in self:
            if rec.user_id:
                continue
            if not rec.email:
                raise ValidationError("Cần nhập email trước khi tạo tài khoản hệ thống.")

            user = self.env['res.users'].sudo().create({
                'name': rec.name,
                'login': rec.email,
                'email': rec.email,
                'groups_id': [(6, 0, [self.env.ref('nhan_su.group_nhan_su_employee').id])],
            })
            rec.user_id = user.id
            rec.message_post(body="Đã tạo tài khoản hệ thống cho nhân viên.")

    def action_nghi_viec(self):
        for rec in self:
            rec.trang_thai = 'inactive'
            rec.message_post(body="Nhân viên đã nghỉ việc")

    def action_kich_hoat(self):
        for rec in self:
            rec.trang_thai = 'active'
            rec.message_post(body="Nhân viên đã được kích hoạt lại")
