# -*- coding: utf-8 -*-
{
    'name': "nhan_su",

    'summary': "Quản lý nhân sự",

    'description': "Module quản lý nhân viên và các chức năng liên quan.",

    'author': "HN-QTDN-17-05-N3",
    'website': "https://github.com/test-gif123/HN-QTDN-17-05-N3",

    'category': 'Human Resources',
    'version': '0.1',
    'license': 'LGPL-3',

    'depends': ['base'],

    'data': [
        'security/ir.model.access.csv',
        'views/nhan_vien.xml',
        'views/menu.xml',
    ],

    'installable': True,
    'application': True,
}
