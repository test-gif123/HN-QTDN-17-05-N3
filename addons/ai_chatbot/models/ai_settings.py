# -*- coding: utf-8 -*-
from odoo import models, fields


class AIChatbotSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ai_chatbot_external_enabled = fields.Boolean(
        string="Bật AI API thật",
        config_parameter='ai_chatbot.external_enabled',
    )
    ai_chatbot_api_key = fields.Char(
        string="API Key",
        config_parameter='ai_chatbot.api_key',
    )
    ai_chatbot_base_url = fields.Char(
        string="API URL",
        default="https://api.openai.com/v1/chat/completions",
        config_parameter='ai_chatbot.base_url',
    )
    ai_chatbot_model = fields.Char(
        string="Model",
        default="gpt-4o-mini",
        config_parameter='ai_chatbot.model',
    )
    ai_chatbot_temperature = fields.Float(
        string="Độ sáng tạo",
        default=0.2,
        config_parameter='ai_chatbot.temperature',
    )
