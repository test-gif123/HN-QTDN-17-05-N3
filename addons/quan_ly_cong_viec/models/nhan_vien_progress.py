# -*- coding: utf-8 -*-
from odoo import models, fields, api


class NhanVienProgress(models.Model):
    _inherit = 'nhan_vien'

    cong_viec_ids = fields.One2many(
        'cong_viec',
        'assigned_to_id',
        string="Công việc được giao",
    )
    tong_cong_viec = fields.Integer(
        "Tổng công việc",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_chua_bat_dau = fields.Integer(
        "Chưa bắt đầu",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_dang_lam = fields.Integer(
        "Đang thực hiện",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_danh_gia = fields.Integer(
        "Đang đánh giá",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_hoan_thanh = fields.Integer(
        "Hoàn thành",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_bi_chan = fields.Integer(
        "Bị chặn",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_da_huy = fields.Integer(
        "Đã hủy",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    cv_qua_han = fields.Integer(
        "Quá hạn",
        compute='_compute_tien_do_cong_viec',
        store=True,
    )
    tien_do_cong_viec = fields.Integer(
        "Tiến độ công việc (%)",
        compute='_compute_tien_do_cong_viec',
        store=True,
        group_operator='avg',
    )
    ty_le_qua_han = fields.Integer(
        "Tỷ lệ quá hạn (%)",
        compute='_compute_tien_do_cong_viec',
        store=True,
        group_operator='avg',
    )

    @api.depends('cong_viec_ids.trang_thai', 'cong_viec_ids.ngay_ket_thuc')
    def _compute_tien_do_cong_viec(self):
        today = fields.Date.context_today(self)
        for employee in self:
            tasks = employee.cong_viec_ids
            active_tasks = tasks.filtered(lambda task: task.trang_thai != 'cancelled')
            total_active = len(active_tasks)
            done_count = len(tasks.filtered(lambda task: task.trang_thai == 'done'))
            overdue_count = len(tasks.filtered(
                lambda task: task.ngay_ket_thuc
                and task.ngay_ket_thuc < today
                and task.trang_thai not in ('done', 'cancelled')
            ))

            employee.tong_cong_viec = len(tasks)
            employee.cv_chua_bat_dau = len(tasks.filtered(lambda task: task.trang_thai == 'todo'))
            employee.cv_dang_lam = len(tasks.filtered(lambda task: task.trang_thai == 'in_progress'))
            employee.cv_danh_gia = len(tasks.filtered(lambda task: task.trang_thai == 'review'))
            employee.cv_hoan_thanh = done_count
            employee.cv_bi_chan = len(tasks.filtered(lambda task: task.trang_thai == 'blocked'))
            employee.cv_da_huy = len(tasks.filtered(lambda task: task.trang_thai == 'cancelled'))
            employee.cv_qua_han = overdue_count
            employee.tien_do_cong_viec = int((done_count / total_active) * 100) if total_active else 0
            employee.ty_le_qua_han = int((overdue_count / total_active) * 100) if total_active else 0
