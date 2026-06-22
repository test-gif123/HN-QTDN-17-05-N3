# -*- coding: utf-8 -*-
import logging
import re
import unicodedata
from datetime import datetime, timedelta

from odoo import models, fields, api
from odoo.tools import html2plaintext

try:
    import requests
except ImportError:  # pragma: no cover - Odoo environments normally include requests
    requests = None

_logger = logging.getLogger(__name__)


class AIChatbotProcessor(models.AbstractModel):
    _name = 'ai.chatbot.processor'
    _description = 'AI Chatbot Processor'

    @api.model
    def process_message(self, room_id, message_content, sender_id=None):
        start_time = datetime.now()
        try:
            detector = self.env['ai.intent.detector']
            intent_result = detector.detect_intent(message_content or '')
            intent = intent_result.get('intent', 'question')
            confidence = intent_result.get('confidence', 0.7)
            entities = intent_result.get('entities', {})

            room = self.env['chat.room'].browse(room_id)
            if not room.exists():
                return {
                    'success': False,
                    'error': 'Phong chat khong ton tai.',
                    'intent': intent,
                    'confidence': confidence,
                }

            clean_message = self._clean_message(message_content)
            lower_message = self._normalize_text(clean_message)
            if self._has_any(lower_message, ['tien do']) and self._has_any(lower_message, ['nhan vien', 'employee']):
                response = self._handle_employee_progress(clean_message)
                intent = 'analytics'
            elif self._has_any(lower_message, ['tien do']) and self._has_any(lower_message, ['du an', 'project']):
                response = self._handle_project_progress(clean_message)
                intent = 'analytics'
            elif self._has_any(lower_message, ['phong ban']) and self._has_any(lower_message, ['qua han', 'tre han']):
                response = self._handle_department_overdue()
                intent = 'warning'
            elif self._has_any(lower_message, ['du an']) and self._has_any(lower_message, ['deadline', 'sap het han', 'den han', 'qua han']):
                response = self._handle_project_deadlines()
                intent = 'warning'
            elif self._has_any(lower_message, ['rui ro', 'phan tich', 'danh gia', 'qua tai', 'risk']):
                response = self._call_external_ai(clean_message, room, sender_id) or self._handle_risk_analysis()
                intent = 'hybrid_ai'
            elif self._has_any(lower_message, ['thong ke', 'tong quan', 'analytics', 'status', 'bao cao']):
                response = self._handle_stats()
                intent = 'analytics'
            elif self._has_any(lower_message, ['viec cua toi', 'task cua toi', 'my tasks', 'mytasks']):
                response = self._handle_my_tasks(sender_id)
            elif self._has_any(lower_message, ['hom nay', 'today']):
                response = self._handle_today_tasks(sender_id)
            elif self._has_any(lower_message, ['tim', 'search', 'find']):
                response = self._handle_search(clean_message)
            elif self._has_any(lower_message, ['uu tien', 'priority', 'khan cap']):
                response = self._handle_priority_tasks()
            elif self._has_any(lower_message, ['tre han', 'qua han', 'deadline', 'sap het han']):
                response = self._handle_warning()
            elif intent == 'summary':
                response = self._handle_summary(room, entities)
            elif intent == 'task_creation':
                response = self._handle_task_creation(clean_message, entities, sender_id)
            elif intent == 'warning':
                response = self._handle_warning()
            elif intent == 'suggestion':
                response = self._handle_suggestion(sender_id)
            else:
                response = self._handle_external_or_question(clean_message, entities, room, sender_id)

            return {
                'success': True,
                'message': response,
                'intent': intent,
                'confidence': confidence,
                'processing_time': (datetime.now() - start_time).total_seconds(),
            }
        except Exception as exc:
            _logger.error('AI chatbot processing error: %s', exc, exc_info=True)
            return {
                'success': False,
                'error': 'AI dang gap loi: %s' % exc,
                'intent': 'question',
                'confidence': 0.0,
            }

    def _clean_message(self, message):
        return re.sub(r'@ai\s*', '', message or '', flags=re.IGNORECASE).strip()

    def _normalize_text(self, text):
        normalized = unicodedata.normalize('NFD', text or '')
        ascii_text = ''.join(ch for ch in normalized if unicodedata.category(ch) != 'Mn')
        return ascii_text.replace('đ', 'd').replace('Đ', 'D').lower()

    def _has_any(self, text, keywords):
        return any(keyword in text for keyword in keywords)

    def _get_param(self, key, default=False):
        return self.env['ir.config_parameter'].sudo().get_param(key, default)

    def _task_model(self):
        return self.env['cong_viec'].sudo()

    def _employee_model(self):
        return self.env['nhan_vien'].sudo()

    def _open_task_domain(self):
        return [('trang_thai', 'not in', ['done', 'cancelled'])]

    def _done_task_domain(self):
        return [('trang_thai', 'in', ['done'])]

    def _format_task(self, task):
        assignee = task.assigned_to_id.name if task.assigned_to_id else 'Chua gan'
        deadline = task.ngay_ket_thuc.strftime('%d/%m/%Y') if task.ngay_ket_thuc else 'Chua co han'
        project = task.du_an_id.name if 'du_an_id' in task._fields and task.du_an_id else 'Khong co du an'
        return '- %s | %s | %s | %s | %s' % (
            task.name,
            assignee,
            project,
            dict(task._fields['priority'].selection).get(task.priority, task.priority),
            deadline,
        )

    def _find_employee_from_message(self, message):
        normalized = self._normalize_text(message)
        employees = self._employee_model().search([])
        for employee in employees:
            if employee.name and self._normalize_text(employee.name) in normalized:
                return employee
        return False

    def _find_project_from_message(self, message):
        normalized = self._normalize_text(message)
        projects = self.env['du_an'].sudo().search([])
        for project in projects:
            if project.name and self._normalize_text(project.name) in normalized:
                return project
        return False

    def _handle_external_or_question(self, message, entities, room, sender_id=None):
        if self._should_use_internal_question(message, entities):
            return self._handle_question(message, entities)

        external_response = self._call_external_ai(message, room, sender_id)
        if external_response:
            return external_response
        return self._handle_question(message, entities)

    def _should_use_internal_question(self, message, entities):
        normalized = self._normalize_text(message)
        target = entities.get('target')
        question_type = entities.get('question_type')
        internal_keywords = [
            'cong viec', 'task', 'deadline', 'han', 'nhan vien', 'employee',
            'ai dang lam', 'nguoi phu trach', 'assignee', 'bao nhieu',
            'so luong', 'trang thai', 'du an', 'phong ban',
        ]
        if target in ('employee', 'task'):
            return self._has_any(normalized, internal_keywords)
        return question_type in ('count', 'status', 'deadline', 'assignee') or self._has_any(normalized, internal_keywords)

    def _external_ai_enabled(self):
        enabled = self._get_param('ai_chatbot.external_enabled', 'False')
        api_key = self._get_param('ai_chatbot.api_key')
        return str(enabled).lower() in ('1', 'true', 'yes') and bool(api_key)

    def _call_external_ai(self, message, room, sender_id=None):
        if not self._external_ai_enabled():
            return False
        if requests is None:
            return "AI API chua san sang vi thieu thu vien requests trong moi truong Python."

        api_key = self._get_param('ai_chatbot.api_key')
        base_url = self._get_param('ai_chatbot.base_url', 'https://api.openai.com/v1/chat/completions')
        model = self._get_param('ai_chatbot.model', 'gpt-4o-mini')
        try:
            temperature = float(self._get_param('ai_chatbot.temperature', '0.2') or 0.2)
        except ValueError:
            temperature = 0.2

        payload = {
            'model': model,
            'messages': [
                {'role': 'system', 'content': self._build_system_prompt(sender_id)},
                {'role': 'user', 'content': message},
            ],
            'temperature': temperature,
            'max_tokens': 700,
        }
        headers = {
            'Authorization': 'Bearer %s' % api_key,
            'Content-Type': 'application/json',
        }

        try:
            response = requests.post(base_url, json=payload, headers=headers, timeout=20)
            if response.status_code >= 400:
                _logger.warning('External AI API error %s: %s', response.status_code, response.text[:500])
                return False
            data = response.json()
            answer = data.get('choices', [{}])[0].get('message', {}).get('content')
            return answer.strip() if answer else False
        except Exception as exc:
            _logger.warning('External AI API unavailable: %s', exc)
            return False

    def _build_system_prompt(self, sender_id=None):
        context = self._build_business_context(sender_id)
        return (
            "Bạn là AI Assistant trong hệ thống Odoo quản lý nhân sự, dự án, công việc và chat nội bộ.\n"
            "Ưu tiên trả lời bằng tiếng Việt, ngắn gọn, có số liệu và gợi ý hành động.\n"
            "Bạn chỉ được dùng dữ liệu nội bộ trong phần CONTEXT khi nói về hệ thống. "
            "Nếu thiếu dữ liệu, hãy nói rõ cần kiểm tra thêm trong Odoo.\n\n"
            "CONTEXT:\n%s"
        ) % context

    def _build_business_context(self, sender_id=None):
        Task = self._task_model()
        Employee = self._employee_model()
        Project = self.env['du_an'].sudo()
        today = fields.Date.context_today(self)

        total_tasks = Task.search_count([])
        open_tasks = Task.search_count(self._open_task_domain())
        done_tasks = Task.search_count(self._done_task_domain())
        overdue_tasks = Task.search_count([
            ('ngay_ket_thuc', '<', today),
            ('trang_thai', 'not in', ['done', 'cancelled']),
        ])
        total_projects = Project.search_count([])
        active_projects = Project.search_count([('trang_thai', 'in', ['planning', 'in_progress', 'review'])])
        total_employees = Employee.search_count([])
        active_employees = Employee.search_count([('trang_thai', '=', 'active')])

        lines = [
            "- Nhân viên: %s tổng, %s đang làm việc" % (total_employees, active_employees),
            "- Dự án: %s tổng, %s đang hoạt động" % (total_projects, active_projects),
            "- Công việc: %s tổng, %s đang mở, %s hoàn thành, %s quá hạn" % (
                total_tasks, open_tasks, done_tasks, overdue_tasks
            ),
        ]

        if sender_id:
            employee = Employee.browse(sender_id)
            if employee.exists():
                lines.append("- Người đang hỏi: %s, phòng ban %s" % (
                    employee.name,
                    employee.phong_ban_id.name or 'chưa có',
                ))

        risky_projects = Project.search([
            ('trang_thai', 'not in', ['done', 'cancelled']),
            ('ngay_ket_thuc', '<=', today + timedelta(days=14)),
        ], order='ngay_ket_thuc asc', limit=5)
        if risky_projects:
            lines.append("- Dự án cần chú ý:")
            for project in risky_projects:
                lines.append("  + %s: %s%%, hạn %s, trạng thái %s" % (
                    project.name,
                    project.tien_do,
                    project.ngay_ket_thuc.strftime('%d/%m/%Y') if project.ngay_ket_thuc else 'chưa có',
                    dict(project._fields['trang_thai'].selection).get(project.trang_thai, project.trang_thai),
                ))

        top_tasks = Task.search(self._open_task_domain(), order='priority desc, ngay_ket_thuc asc', limit=8)
        if top_tasks:
            lines.append("- Công việc đang mở nổi bật:")
            for task in top_tasks:
                lines.append("  + %s" % self._format_task(task).lstrip('- '))

        recent_messages = self.env['chat.message'].sudo().search([
            ('content', 'not ilike', '@ai'),
            ('is_ai_response', '=', False),
        ], order='create_date desc', limit=5)
        if recent_messages:
            lines.append("- Chat gần đây:")
            for msg in recent_messages:
                content = html2plaintext(msg.content or '')[:120]
                lines.append("  + %s: %s" % (msg.sender_id.name or 'Không rõ', content))

        return "\n".join(lines)

    def _handle_question(self, message, entities):
        lower_message = message.lower()
        target = entities.get('target')
        question_type = entities.get('question_type')
        if target == 'employee' or self._has_any(lower_message, ['nhan vien', 'employee', 'team', 'thanh vien']):
            return self._handle_employee_question()
        if question_type == 'deadline' or self._has_any(lower_message, ['deadline', 'han']):
            return self._handle_warning()
        if question_type == 'assignee' or self._has_any(lower_message, ['ai dang lam', 'nguoi phu trach', 'assignee']):
            return self._handle_assignee_question()
        return self._handle_task_overview()

    def _handle_task_overview(self):
        Task = self._task_model()
        total = Task.search_count([])
        open_count = Task.search_count(self._open_task_domain())
        done_count = Task.search_count(self._done_task_domain())
        overdue_count = Task.search_count([
            ('ngay_ket_thuc', '<', fields.Date.context_today(self)),
            ('trang_thai', 'not in', ['done', 'cancelled']),
        ])
        return (
            "Tong quan cong viec:\n"
            "- Tong so: %s\n"
            "- Dang mo: %s\n"
            "- Da hoan thanh: %s\n"
            "- Tre han: %s\n\n"
            "Ban co the hoi: @ai viec cua toi, @ai deadline, @ai tao task ..."
        ) % (total, open_count, done_count, overdue_count)

    def _handle_employee_question(self):
        Employee = self._employee_model()
        employees = Employee.search([('trang_thai', '=', 'active')], limit=10)
        total = Employee.search_count([('trang_thai', '=', 'active')])
        if not employees:
            return "Chua co nhan vien dang hoat dong trong he thong."
        lines = ["Nhan vien dang hoat dong: %s" % total]
        for employee in employees:
            dept = employee.phong_ban_id.name if employee.phong_ban_id else 'Chua co phong ban'
            lines.append("- %s | %s" % (employee.name, dept))
        return "\n".join(lines)

    def _handle_assignee_question(self):
        tasks = self._task_model().search(self._open_task_domain(), order='assigned_to_id, ngay_ket_thuc', limit=12)
        if not tasks:
            return "Hien khong co cong viec dang mo."
        lines = ["Danh sach cong viec dang phan cong:"]
        lines += [self._format_task(task) for task in tasks]
        return "\n".join(lines)

    def _handle_employee_progress(self, message):
        employee = self._find_employee_from_message(message)
        if not employee:
            top = self._employee_model().search([('tong_cong_viec', '>', 0)], order='tien_do_cong_viec desc', limit=8)
            if not top:
                return "Chua co du lieu tien do nhan vien."
            lines = ["Tien do nhan vien noi bat:"]
            for item in top:
                lines.append("- %s: %s%% | %s/%s hoan thanh | %s qua han" % (
                    item.name,
                    item.tien_do_cong_viec,
                    item.cv_hoan_thanh,
                    item.tong_cong_viec,
                    item.cv_qua_han,
                ))
            lines.append("\nBan co the hoi: @ai tien do Nguyen Van An")
            return "\n".join(lines)

        tasks = self._task_model().search([('assigned_to_id', '=', employee.id)], order='ngay_ket_thuc asc')
        lines = [
            "Tien do cua %s:" % employee.name,
            "- Phong ban: %s" % (employee.phong_ban_id.name or 'Chua co'),
            "- Tong cong viec: %s" % employee.tong_cong_viec,
            "- Hoan thanh: %s" % employee.cv_hoan_thanh,
            "- Dang lam: %s" % employee.cv_dang_lam,
            "- Dang danh gia: %s" % employee.cv_danh_gia,
            "- Chua bat dau: %s" % employee.cv_chua_bat_dau,
            "- Qua han: %s" % employee.cv_qua_han,
            "- Tien do: %s%%" % employee.tien_do_cong_viec,
        ]
        if tasks:
            lines.append("\nCong viec gan day:")
            lines += [self._format_task(task) for task in tasks[:8]]
        return "\n".join(lines)

    def _handle_department_overdue(self):
        Task = self._task_model()
        today = fields.Date.context_today(self)
        departments = self.env['phong_ban'].sudo().search([], order='name')
        rows = []
        for department in departments:
            count = Task.search_count([
                ('phong_ban_id', '=', department.id),
                ('ngay_ket_thuc', '<', today),
                ('trang_thai', 'not in', ['done', 'cancelled']),
            ])
            if count:
                rows.append((department.name, count))
        if not rows:
            return "Khong co phong ban nao co cong viec qua han."
        rows.sort(key=lambda item: item[1], reverse=True)
        lines = ["Phong ban co cong viec qua han:"]
        lines += ["- %s: %s viec qua han" % row for row in rows]
        return "\n".join(lines)

    def _handle_project_progress(self, message):
        project = self._find_project_from_message(message)
        Project = self.env['du_an'].sudo()
        projects = project if project else Project.search([], order='ngay_ket_thuc asc')
        if not project:
            projects = projects.sorted(lambda item: (-item.tien_do, item.ngay_ket_thuc or fields.Date.today()))[:8]
        if not projects:
            return "Chua co du lieu du an."
        lines = ["Tien do du an:"]
        for item in projects:
            lines.append("- %s: %s%% | %s/%s cong viec | Trang thai: %s | Han: %s" % (
                item.name,
                item.tien_do,
                item.so_cong_viec_hoan_thanh,
                item.so_cong_viec,
                dict(item._fields['trang_thai'].selection).get(item.trang_thai, item.trang_thai),
                item.ngay_ket_thuc.strftime('%d/%m/%Y') if item.ngay_ket_thuc else 'Chua co',
            ))
        return "\n".join(lines)

    def _handle_project_deadlines(self):
        Project = self.env['du_an'].sudo()
        today = fields.Date.context_today(self)
        projects = Project.search([
            ('trang_thai', 'not in', ['done', 'cancelled']),
            ('ngay_ket_thuc', '<=', today + timedelta(days=14)),
        ], order='ngay_ket_thuc asc', limit=10)
        if not projects:
            return "Khong co du an nao sap den han trong 14 ngay."
        lines = ["Du an sap den han hoac qua han:"]
        for project in projects:
            overdue = project.ngay_ket_thuc < today if project.ngay_ket_thuc else False
            lines.append("- %s | Han: %s | Tien do: %s%% | %s" % (
                project.name,
                project.ngay_ket_thuc.strftime('%d/%m/%Y') if project.ngay_ket_thuc else 'Chua co',
                project.tien_do,
                'QUA HAN' if overdue else 'Sap den han',
            ))
        return "\n".join(lines)

    def _handle_risk_analysis(self):
        Task = self._task_model()
        Project = self.env['du_an'].sudo()
        today = fields.Date.context_today(self)

        open_tasks = Task.search(self._open_task_domain())
        overdue_tasks = open_tasks.filtered(lambda task: task.ngay_ket_thuc and task.ngay_ket_thuc < today)
        urgent_tasks = open_tasks.filtered(lambda task: task.priority in ('critical', 'high'))
        risky_projects = Project.search([
            ('trang_thai', 'not in', ['done', 'cancelled']),
            ('ngay_ket_thuc', '<=', today + timedelta(days=14)),
        ], order='ngay_ket_thuc asc', limit=5)

        employee_risks = []
        for employee in self._employee_model().search([]):
            active_count = Task.search_count([
                ('assigned_to_id', '=', employee.id),
                ('trang_thai', 'not in', ['done', 'cancelled']),
            ])
            overdue_count = Task.search_count([
                ('assigned_to_id', '=', employee.id),
                ('ngay_ket_thuc', '<', today),
                ('trang_thai', 'not in', ['done', 'cancelled']),
            ])
            if active_count >= 3 or overdue_count:
                employee_risks.append((employee.name, active_count, overdue_count))
        employee_risks.sort(key=lambda item: (item[2], item[1]), reverse=True)

        lines = [
            "Danh gia rui ro he thong:",
            "- Cong viec dang mo: %s" % len(open_tasks),
            "- Cong viec qua han: %s" % len(overdue_tasks),
            "- Cong viec uu tien cao/khan cap: %s" % len(urgent_tasks),
            "- Du an can chu y trong 14 ngay: %s" % len(risky_projects),
        ]

        if risky_projects:
            lines.append("\nDu an rui ro:")
            for project in risky_projects:
                lines.append("- %s | tien do %s%% | han %s" % (
                    project.name,
                    project.tien_do,
                    project.ngay_ket_thuc.strftime('%d/%m/%Y') if project.ngay_ket_thuc else 'chua co',
                ))

        if employee_risks:
            lines.append("\nNhan vien can theo doi:")
            for name, active_count, overdue_count in employee_risks[:5]:
                lines.append("- %s: %s viec dang mo, %s qua han" % (name, active_count, overdue_count))

        lines.append("\nGoi y hanh dong:")
        if overdue_tasks:
            lines.append("- Xu ly nhom viec qua han truoc, dac biet viec co uu tien cao.")
        if risky_projects:
            lines.append("- Hop nhanh voi quan ly du an sap den han de chot pham vi con lai.")
        if employee_risks:
            lines.append("- Can bang lai phan cong cho nhan vien co nhieu viec dang mo/qua han.")
        if not (overdue_tasks or risky_projects or employee_risks):
            lines.append("- He thong dang on dinh, tiep tuc theo doi deadline hang ngay.")

        return "\n".join(lines)

    def _handle_summary(self, room, entities):
        domain = [
            ('room_id', '=', room.id),
            ('content', 'not ilike', '@ai'),
            ('is_ai_response', '=', False),
        ]
        today = fields.Date.context_today(self)
        time_range = entities.get('time_range', 'all')
        if time_range == 'today':
            domain.append(('create_date', '>=', fields.Datetime.to_string(datetime.combine(today, datetime.min.time()))))
        elif time_range == 'this_week':
            start_week = today - timedelta(days=today.weekday())
            domain.append(('create_date', '>=', fields.Datetime.to_string(datetime.combine(start_week, datetime.min.time()))))
        elif time_range == 'this_month':
            start_month = today.replace(day=1)
            domain.append(('create_date', '>=', fields.Datetime.to_string(datetime.combine(start_month, datetime.min.time()))))

        messages = self.env['chat.message'].sudo().search(domain, order='create_date desc', limit=30)
        if not messages:
            return "Chua co noi dung chat nao de tom tat."

        by_sender = {}
        for msg in messages:
            sender = msg.sender_id.name or 'Khong ro'
            by_sender[sender] = by_sender.get(sender, 0) + 1

        lines = ["Tom tat phong %s:" % room.name, "- So tin nhan: %s" % len(messages)]
        lines.append("- Thanh vien tham gia: %s" % ', '.join(by_sender.keys()))
        lines.append("- Noi dung gan day:")
        for msg in reversed(messages[:5]):
            lines.append("  + %s: %s" % (msg.sender_id.name, (msg.content or '')[:120]))
        return "\n".join(lines)

    def _handle_task_creation(self, message, entities, sender_id=None):
        title = entities.get('title') or re.sub(
            r'^(tao|them|create|add)\s*(task|cong viec|nhiem vu)?\s*',
            '',
            message,
            flags=re.IGNORECASE,
        ).strip()
        title = title or 'Cong viec moi tu chat'
        if len(title) > 120:
            title = title[:120]

        priority = entities.get('priority') or 'medium'
        priority_map = {
            'low': 'low',
            'normal': 'medium',
            'medium': 'medium',
            'high': 'high',
            'urgent': 'critical',
            'critical': 'critical',
        }
        deadline = self._parse_deadline(entities.get('deadline')) or (fields.Date.context_today(self) + timedelta(days=7))

        project = self._find_project_from_message(message)
        task_vals = {
            'name': title,
            'mo_ta': 'Tao tu AI chat: %s' % message,
            'assigned_to_id': sender_id or False,
            'ngay_bat_dau': fields.Date.context_today(self),
            'ngay_ket_thuc': deadline,
            'trang_thai': 'todo',
            'priority': priority_map.get(priority, 'medium'),
        }
        if project:
            task_vals['du_an_id'] = project.id

        task = self._task_model().create(task_vals)
        return (
            "Da tao cong viec moi:\n"
            "- Ten: %s\n"
            "- Du an: %s\n"
            "- Nguoi phu trach: %s\n"
            "- Han: %s\n"
            "- Uu tien: %s"
        ) % (
            task.name,
            task.du_an_id.name if 'du_an_id' in task._fields and task.du_an_id else 'Khong co',
            task.assigned_to_id.name if task.assigned_to_id else 'Chua gan',
            task.ngay_ket_thuc.strftime('%d/%m/%Y'),
            dict(task._fields['priority'].selection).get(task.priority, task.priority),
        )

    def _parse_deadline(self, value):
        if not value:
            return False
        today = fields.Date.context_today(self)
        match = re.search(r'(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?', value)
        if not match:
            return False
        day = int(match.group(1))
        month = int(match.group(2))
        year = int(match.group(3) or today.year)
        if year < 100:
            year += 2000
        try:
            return datetime(year, month, day).date()
        except ValueError:
            return False

    def _handle_warning(self):
        Task = self._task_model()
        today = fields.Date.context_today(self)
        overdue_tasks = Task.search([
            ('ngay_ket_thuc', '<', today),
            ('trang_thai', 'not in', ['done', 'cancelled']),
        ], order='ngay_ket_thuc asc', limit=10)
        upcoming_tasks = Task.search([
            ('ngay_ket_thuc', '>=', today),
            ('ngay_ket_thuc', '<=', today + timedelta(days=3)),
            ('trang_thai', 'not in', ['done', 'cancelled']),
        ], order='ngay_ket_thuc asc', limit=10)

        lines = ["Canh bao deadline:"]
        if overdue_tasks:
            lines.append("Tre han:")
            lines += [self._format_task(task) for task in overdue_tasks]
        else:
            lines.append("- Khong co cong viec tre han.")

        if upcoming_tasks:
            lines.append("\nSap den han trong 3 ngay:")
            lines += [self._format_task(task) for task in upcoming_tasks]
        return "\n".join(lines)

    def _handle_suggestion(self, sender_id=None):
        domain = self._open_task_domain()
        if sender_id:
            domain.append(('assigned_to_id', '=', sender_id))
        tasks = self._task_model().search(domain, order='priority desc, ngay_ket_thuc asc', limit=5)
        if not tasks and sender_id:
            tasks = self._task_model().search(self._open_task_domain(), order='priority desc, ngay_ket_thuc asc', limit=5)
        if not tasks:
            return "Hien chua co cong viec dang mo de goi y."

        lines = ["Nen uu tien cac cong viec sau:"]
        lines += [self._format_task(task) for task in tasks]
        return "\n".join(lines)

    def _handle_my_tasks(self, sender_id=None):
        if not sender_id:
            return "Toi chua xac dinh duoc nhan vien hien tai."
        tasks = self._task_model().search(
            self._open_task_domain() + [('assigned_to_id', '=', sender_id)],
            order='priority desc, ngay_ket_thuc asc',
            limit=12,
        )
        if not tasks:
            return "Ban hien khong co cong viec dang mo."
        lines = ["Cong viec cua ban:"]
        lines += [self._format_task(task) for task in tasks]
        return "\n".join(lines)

    def _handle_today_tasks(self, sender_id=None):
        today = fields.Date.context_today(self)
        domain = [
            ('ngay_ket_thuc', '=', today),
            ('trang_thai', 'not in', ['done', 'cancelled']),
        ]
        if sender_id:
            domain.append(('assigned_to_id', '=', sender_id))
        tasks = self._task_model().search(domain, order='priority desc, name', limit=12)
        if not tasks:
            return "Hom nay khong co cong viec nao den han."
        lines = ["Cong viec den han hom nay:"]
        lines += [self._format_task(task) for task in tasks]
        return "\n".join(lines)

    def _handle_search(self, message):
        keyword = re.sub(r'^(tim|tim kiem|search|find)\s*(task|cong viec|nhiem vu)?\s*', '', message, flags=re.IGNORECASE).strip()
        if not keyword:
            return "Ban hay nhap tu khoa can tim. Vi du: @ai tim login"
        tasks = self._task_model().search([
            '|',
            ('name', 'ilike', keyword),
            ('mo_ta', 'ilike', keyword),
        ], order='ngay_ket_thuc asc', limit=10)
        if not tasks:
            return "Khong tim thay cong viec nao voi tu khoa: %s" % keyword
        lines = ["Ket qua tim kiem '%s':" % keyword]
        lines += [self._format_task(task) for task in tasks]
        return "\n".join(lines)

    def _handle_priority_tasks(self):
        tasks = self._task_model().search(
            self._open_task_domain() + [('priority', 'in', ['critical', 'high'])],
            order='priority desc, ngay_ket_thuc asc',
            limit=10,
        )
        if not tasks:
            return "Khong co cong viec uu tien cao dang mo."
        lines = ["Cong viec uu tien cao:"]
        lines += [self._format_task(task) for task in tasks]
        return "\n".join(lines)

    def _handle_stats(self):
        Task = self._task_model()
        Employee = self._employee_model()
        lines = [
            "Thong ke tong quan:",
            "- Nhan vien dang hoat dong: %s" % Employee.search_count([('trang_thai', '=', 'active')]),
            "- Tong cong viec: %s" % Task.search_count([]),
            "- Cong viec dang mo: %s" % Task.search_count(self._open_task_domain()),
            "- Cong viec tre han: %s" % Task.search_count([
                ('ngay_ket_thuc', '<', fields.Date.context_today(self)),
                ('trang_thai', 'not in', ['done', 'cancelled']),
            ]),
            "",
            "Theo trang thai:",
        ]
        status_labels = dict(Task._fields['trang_thai'].selection)
        for status, label in Task._fields['trang_thai'].selection:
            lines.append("- %s: %s" % (label, Task.search_count([('trang_thai', '=', status)])))

        lines.append("\nTheo uu tien:")
        for priority, label in Task._fields['priority'].selection:
            lines.append("- %s: %s" % (label, Task.search_count([('priority', '=', priority)])))
        return "\n".join(lines)
