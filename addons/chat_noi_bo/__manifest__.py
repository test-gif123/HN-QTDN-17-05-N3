# -*- coding: utf-8 -*-
{
    'name': "Chat Noi Bo",
    'summary': "He thong chat noi bo cho nhan vien",
    'description': """
        Chat Noi Bo
        ===========

        Tinh nang chinh:
        - Tao phong chat chung, phong ban va rieng tu
        - Quan ly thanh vien theo nhan vien
        - Gui tin nhan text va file dinh kem
        - Theo doi doc/chua doc
        - Thong bao tin nhan moi
        - Tich hop AI chatbot qua module ai_chatbot
    """,
    'author': "HN-QTDN-17-05-N3",
    'website': "https://github.com/test-gif123/HN-QTDN-17-05-N3",
    'category': 'Productivity',
    'version': '15.0.1.1.0',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
        'mail',
        'bus',
        'nhan_su',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/chat_room_data.xml',
        'views/chat_room_views.xml',
        'views/chat_message_views.xml',
        'views/chat_window_views.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'chat_noi_bo/static/src/css/chat_window.css',
            'chat_noi_bo/static/src/js/chat_window.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}

