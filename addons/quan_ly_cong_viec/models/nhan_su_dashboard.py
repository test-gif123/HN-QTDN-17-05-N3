# -*- coding: utf-8 -*-
from markupsafe import Markup

from odoo import models, fields, api


class NhanSuDashboard(models.Model):
    _name = 'nhan_su.dashboard'
    _description = 'Dashboard nhân sự'
    _rec_name = 'name'

    name = fields.Char(default="Dashboard nhân sự", readonly=True)
    tong_nhan_vien = fields.Integer("Tổng nhân viên", compute='_compute_dashboard')
    dang_lam_viec = fields.Integer("Đang làm việc", compute='_compute_dashboard')
    thu_viec = fields.Integer("Thử việc", compute='_compute_dashboard')
    nghi_viec = fields.Integer("Nghỉ việc", compute='_compute_dashboard')
    tong_cong_viec = fields.Integer("Tổng công việc", compute='_compute_dashboard')
    cong_viec_hoan_thanh = fields.Integer("Công việc hoàn thành", compute='_compute_dashboard')
    cong_viec_qua_han = fields.Integer("Công việc quá hạn", compute='_compute_dashboard')
    tien_do_trung_binh = fields.Integer("Tiến độ trung bình (%)", compute='_compute_dashboard')
    thong_ke_phong_ban_html = fields.Html("Thống kê phòng ban", compute='_compute_dashboard')
    top_nhan_vien_html = fields.Html("Top nhân viên", compute='_compute_dashboard')
    nhan_vien_qua_han_html = fields.Html("Nhân viên có việc quá hạn", compute='_compute_dashboard')

    @api.depends()
    def _compute_dashboard(self):
        Employee = self.env['nhan_vien'].sudo()
        Task = self.env['cong_viec'].sudo()
        today = fields.Date.context_today(self)

        employees = Employee.search([])
        tasks = Task.search([])
        active_tasks = tasks.filtered(lambda task: task.trang_thai != 'cancelled')
        done_tasks = tasks.filtered(lambda task: task.trang_thai == 'done')
        overdue_tasks = tasks.filtered(
            lambda task: task.ngay_ket_thuc
            and task.ngay_ket_thuc < today
            and task.trang_thai not in ('done', 'cancelled')
        )

        department_lines = []
        departments = self.env['phong_ban'].sudo().search([], order='name')
        for department in departments:
            dept_employees = employees.filtered(lambda employee: employee.phong_ban_id == department)
            if not dept_employees:
                continue
            dept_tasks = tasks.filtered(lambda task: task.assigned_to_id in dept_employees)
            dept_done = dept_tasks.filtered(lambda task: task.trang_thai == 'done')
            percent = int((len(dept_done) / len(dept_tasks)) * 100) if dept_tasks else 0
            department_lines.append(
                "<tr><td>%s</td><td class='text-right'>%s</td><td class='text-right'>%s</td><td>%s%%</td></tr>"
                % (department.name, len(dept_employees), len(dept_tasks), percent)
            )

        top_lines = []
        ranked = sorted(
            employees,
            key=lambda employee: (
                employee.cv_hoan_thanh if 'cv_hoan_thanh' in employee._fields else 0,
                employee.tien_do_cong_viec if 'tien_do_cong_viec' in employee._fields else 0,
            ),
            reverse=True,
        )[:5]
        for index, employee in enumerate(ranked, start=1):
            top_lines.append(
                "<tr><td>%s</td><td>%s</td><td class='text-right'>%s</td><td>%s%%</td></tr>"
                % (
                    index,
                    employee.name,
                    employee.cv_hoan_thanh if 'cv_hoan_thanh' in employee._fields else 0,
                    employee.tien_do_cong_viec if 'tien_do_cong_viec' in employee._fields else 0,
                )
            )

        overdue_lines = []
        for employee in employees.filtered(lambda emp: emp.cv_qua_han if 'cv_qua_han' in emp._fields else 0):
            overdue_lines.append(
                "<tr><td>%s</td><td>%s</td><td class='text-right text-danger'>%s</td></tr>"
                % (
                    employee.name,
                    employee.phong_ban_id.name or "",
                    employee.cv_qua_han,
                )
            )

        for dashboard in self:
            dashboard.tong_nhan_vien = len(employees)
            dashboard.dang_lam_viec = len(employees.filtered(lambda employee: employee.trang_thai == 'active'))
            dashboard.thu_viec = len(employees.filtered(lambda employee: employee.trang_thai == 'probation'))
            dashboard.nghi_viec = len(employees.filtered(lambda employee: employee.trang_thai == 'inactive'))
            dashboard.tong_cong_viec = len(tasks)
            dashboard.cong_viec_hoan_thanh = len(done_tasks)
            dashboard.cong_viec_qua_han = len(overdue_tasks)
            dashboard.tien_do_trung_binh = int((len(done_tasks) / len(active_tasks)) * 100) if active_tasks else 0
            dashboard.thong_ke_phong_ban_html = Markup(
                "<table class='table table-sm table-hover'><thead><tr><th>Phòng ban</th><th class='text-right'>Nhân viên</th><th class='text-right'>Công việc</th><th>Tiến độ</th></tr></thead><tbody>%s</tbody></table>"
                % ("".join(department_lines) or "<tr><td colspan='4'>Chưa có dữ liệu phòng ban.</td></tr>")
            )
            dashboard.top_nhan_vien_html = Markup(
                "<table class='table table-sm table-hover'><thead><tr><th>#</th><th>Nhân viên</th><th class='text-right'>Hoàn thành</th><th>Tiến độ</th></tr></thead><tbody>%s</tbody></table>"
                % ("".join(top_lines) or "<tr><td colspan='4'>Chưa có dữ liệu công việc.</td></tr>")
            )
            dashboard.nhan_vien_qua_han_html = Markup(
                "<table class='table table-sm table-hover'><thead><tr><th>Nhân viên</th><th>Phòng ban</th><th class='text-right'>Quá hạn</th></tr></thead><tbody>%s</tbody></table>"
                % ("".join(overdue_lines) or "<tr><td colspan='3'>Không có nhân viên quá hạn.</td></tr>")
            )

    def action_open_employees(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nhân viên',
            'res_model': 'nhan_vien',
            'view_mode': 'kanban,tree,form',
        }

    def action_open_tasks(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Công việc',
            'res_model': 'cong_viec',
            'view_mode': 'tree,kanban,form,calendar',
        }

    def action_open_overdue_tasks(self):
        today = fields.Date.context_today(self)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Công việc quá hạn',
            'res_model': 'cong_viec',
            'view_mode': 'tree,kanban,form',
            'domain': [
                ('ngay_ket_thuc', '<', today),
                ('trang_thai', 'not in', ['done', 'cancelled']),
            ],
        }
