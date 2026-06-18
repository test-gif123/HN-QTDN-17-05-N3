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

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    'category': 'Project',
    'version': '0.3',
    'license': 'LGPL-3',

    'depends': ['base', 'mail', 'nhan_su'],

    'data': [
        'security/ir.model.access.csv',
        'views/du_an.xml',
        'views/menu.xml',
    ],

    'installable': True,
    'application': True,
}