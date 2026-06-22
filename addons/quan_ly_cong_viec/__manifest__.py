# -*- coding: utf-8 -*-
{
    'name': "Quản lý công việc",

    'summary': "Quản lý công việc độc lập",

    'description': """
        Module quản lý công việc:
        - Tạo và quản lý công việc độc lập
        - Phân công người thực hiện
        - Theo dõi trạng thái và tiến độ
        - Xem công việc theo Kanban, danh sách, lịch
    """,

    'author': "HN-QTDN-17-05-N3",
    'website': "https://github.com/test-gif123/HN-QTDN-17-05-N3",

    'category': 'Project',
    'version': '0.5',
    'license': 'LGPL-3',

    'depends': ['base', 'mail', 'nhan_su', 'quan_ly_du_an'],

    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/dashboard_data.xml',
        'data/demo_data.xml',
        'data/final_setup.xml',
        'views/cong_viec.xml',
        'views/nhan_vien_progress_views.xml',
        'views/nhan_su_dashboard_views.xml',
        'views/report_wizard_views.xml',
        'report/cong_viec_reports.xml',
        'views/menu.xml',
    ],

    'installable': True,
    'application': True,
}

