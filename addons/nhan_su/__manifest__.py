# -*- coding: utf-8 -*-
{
    'name': "Quản lý Nhân sự",

    'summary': "Quản lý nhân viên, phòng ban, chức vụ",

    'description': """
        Module quản lý nhân sự:
        - Quản lý hồ sơ nhân viên (thông tin cá nhân, ảnh, liên lạc)
        - Phân loại theo phòng ban và chức vụ
        - Theo dõi trạng thái nhân viên
        - Thống kê số dự án và công việc đang phụ trách
        - Tích hợp với Quản lý dự án và Công việc
    """,

    'author': "HN-QTDN-17-05-N3",
    'website': "https://github.com/test-gif123/HN-QTDN-17-05-N3",

    'category': 'Human Resources',
    'version': '0.2',
    'license': 'LGPL-3',

    'depends': ['base', 'mail'],

    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/nhan_vien.xml',
        'report/nhan_vien_reports.xml',
        'views/menu.xml',
    ],

    'installable': True,
    'application': True,
}

