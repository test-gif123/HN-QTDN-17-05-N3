# -*- coding: utf-8 -*-
{
    'name': "Quản lý dự án",

    'summary': "Quản lý dự án",

    'description': """
        Module quản lý dự án:
        - Tạo và quản lý dự án
        - Theo dõi trạng thái dự án theo các giai đoạn
        - Phân công quản lý dự án
        - Xem dự án theo Kanban và danh sách
        - Tích hợp với module Quản lý công việc
    """,

    'author': "HN-QTDN-17-05-N3",
    'website': "https://github.com/test-gif123/HN-QTDN-17-05-N3",

    'category': 'Project',
    'version': '0.3',
    'license': 'LGPL-3',

    'depends': ['base', 'mail', 'nhan_su'],

    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/du_an.xml',
        'report/du_an_reports.xml',
        'views/menu.xml',
    ],

    'installable': True,
    'application': True,
}

