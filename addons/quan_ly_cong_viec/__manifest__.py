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

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    'category': 'Project',
    'version': '0.5',
    'license': 'LGPL-3',

    'depends': ['base', 'mail', 'nhan_su'],

    'data': [
        'security/ir.model.access.csv',
        'views/cong_viec.xml',
        'views/menu.xml',
    ],

    'installable': True,
    'application': True,
}
