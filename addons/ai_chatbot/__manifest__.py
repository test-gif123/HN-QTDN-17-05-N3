# -*- coding: utf-8 -*-
{
    'name': 'AI Chatbot Assistant',
    'version': '15.0.1.1.0',
    'category': 'Productivity',
    'summary': 'AI Assistant tich hop vao Chat Noi Bo de quan ly cong viec va nhan vien',
    'description': """
AI Chatbot Assistant cho Chat Noi Bo

Tinh nang:
- Tra loi cau hoi ve cong viec, deadline, nguoi phu trach va nhan vien
- Tom tat cuoc tro chuyen trong phong chat
- Tao cong viec moi tu chat
- Canh bao deadline va cong viec tre
- Goi y viec can lam tiep theo

Cach su dung:
Trong bat ky phong chat nao, go @ai truoc cau hoi.
Vi du: @ai co bao nhieu cong viec? hoac @ai tom tat chat hom nay
    """,
    'author': 'HN-QTDN-17-05-N3',
    'website': 'https://github.com/test-gif123/HN-QTDN-17-05-N3',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'nhan_su',
        'chat_noi_bo',
        'quan_ly_cong_viec',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/ai_user_data.xml',
        'views/chat_room_views.xml',
        'views/ai_settings_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ai_chatbot/static/src/css/chat_widget.css',
            'ai_chatbot/static/src/css/floating_widget.css',
            'ai_chatbot/static/src/js/chat_widget.js',
            'ai_chatbot/static/src/js/chat_window_extend.js',
            'ai_chatbot/static/src/js/floating_widget.js',
        ],
    },
    'qweb': [
        'static/src/xml/chat_widget.xml',
    ],
    'demo': [],
    'installable': True,
    'application': False,
    'auto_install': False,
}

