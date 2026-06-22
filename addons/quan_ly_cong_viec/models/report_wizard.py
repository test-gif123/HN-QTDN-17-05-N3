# -*- coding: utf-8 -*-
import base64
import csv
import io

from markupsafe import Markup

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class QLCVReportWizard(models.TransientModel):
    _name = 'qlcv.report.wizard'
    _description = 'Báo cáo tổng hợp cuối kỳ'

    ngay_bat_dau = fields.Date("Từ ngày", required=True, default=lambda self: fields.Date.today().replace(day=1))
    ngay_ket_thuc = fields.Date("Đến ngày", required=True, default=lambda self: fields.Date.today())
    summary_html = fields.Html("Tổng hợp", compute='_compute_summary')
    export_file = fields.Binary("File Excel/CSV", readonly=True)
    export_filename = fields.Char("Tên file", readonly=True)

    @api.constrains('ngay_bat_dau', 'ngay_ket_thuc')
    def _check_dates(self):
        for wizard in self:
            if wizard.ngay_bat_dau and wizard.ngay_ket_thuc and wizard.ngay_bat_dau > wizard.ngay_ket_thuc:
                raise ValidationError("Từ ngày không được lớn hơn đến ngày.")

    def _get_tasks(self):
        self.ensure_one()
        return self.env['cong_viec'].sudo().search([
            ('ngay_ket_thuc', '>=', self.ngay_bat_dau),
            ('ngay_ket_thuc', '<=', self.ngay_ket_thuc),
        ], order='ngay_ket_thuc, assigned_to_id, du_an_id')

    def _get_projects(self):
        self.ensure_one()
        return self.env['du_an'].sudo().search([
            ('ngay_ket_thuc', '>=', self.ngay_bat_dau),
            ('ngay_ket_thuc', '<=', self.ngay_ket_thuc),
        ], order='ngay_ket_thuc, name')

    @api.depends('ngay_bat_dau', 'ngay_ket_thuc')
    def _compute_summary(self):
        for wizard in self:
            if not wizard.ngay_bat_dau or not wizard.ngay_ket_thuc:
                wizard.summary_html = ""
                continue

            tasks = wizard._get_tasks()
            projects = wizard._get_projects()
            employees = self.env['nhan_vien'].sudo().search([])
            done_tasks = tasks.filtered(lambda task: task.trang_thai == 'done')
            overdue_tasks = tasks.filtered(
                lambda task: task.ngay_ket_thuc
                and task.ngay_ket_thuc < fields.Date.context_today(self)
                and task.trang_thai not in ('done', 'cancelled')
            )
            avg_progress = int(sum(tasks.mapped('tien_do')) / len(tasks)) if tasks else 0

            wizard.summary_html = Markup("""
                <div class="row">
                  <div class="col-3"><strong>Nhân viên</strong><br/>%s</div>
                  <div class="col-3"><strong>Dự án trong kỳ</strong><br/>%s</div>
                  <div class="col-3"><strong>Công việc trong kỳ</strong><br/>%s</div>
                  <div class="col-3"><strong>Tiến độ TB</strong><br/>%s%%</div>
                </div>
                <hr/>
                <p><strong>Hoàn thành:</strong> %s công việc | <strong>Quá hạn:</strong> %s công việc</p>
            """ % (len(employees), len(projects), len(tasks), avg_progress, len(done_tasks), len(overdue_tasks)))

    def action_export_csv(self):
        self.ensure_one()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Loai du lieu', 'Ten', 'Du an', 'Nhan vien/Quan ly', 'Phong ban',
            'Ngay bat dau', 'Ngay ket thuc', 'Trang thai', 'Tien do', 'Uu tien',
        ])

        status_labels = dict(self.env['cong_viec']._fields['trang_thai'].selection)
        priority_labels = dict(self.env['cong_viec']._fields['priority'].selection)
        for task in self._get_tasks():
            writer.writerow([
                'Cong viec',
                task.name,
                task.du_an_id.name or '',
                task.assigned_to_id.name or '',
                task.phong_ban_id.name or '',
                task.ngay_bat_dau or '',
                task.ngay_ket_thuc or '',
                status_labels.get(task.trang_thai, task.trang_thai),
                task.tien_do,
                priority_labels.get(task.priority, task.priority),
            ])

        project_status_labels = dict(self.env['du_an']._fields['trang_thai'].selection)
        for project in self._get_projects():
            writer.writerow([
                'Du an',
                project.name,
                '',
                project.quan_ly_id.name or '',
                '',
                project.ngay_bat_dau or '',
                project.ngay_ket_thuc or '',
                project_status_labels.get(project.trang_thai, project.trang_thai),
                project.tien_do,
                '',
            ])

        content = output.getvalue().encode('utf-8-sig')
        self.write({
            'export_file': base64.b64encode(content),
            'export_filename': 'bao_cao_cuoi_ky_%s_%s.csv' % (self.ngay_bat_dau, self.ngay_ket_thuc),
        })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Báo cáo cuối kỳ',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_print_pdf(self):
        dashboard = self.env.ref('quan_ly_cong_viec.dashboard_nhan_su_main', raise_if_not_found=False)
        if not dashboard:
            dashboard = self.env['nhan_su.dashboard'].sudo().create({'name': 'Dashboard nhân sự'})
        return self.env.ref('quan_ly_cong_viec.action_report_nhan_su_summary').report_action(dashboard)
