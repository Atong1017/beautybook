from django.urls import path
from . import views

urlpatterns = [
    # LINE Bot Webhook URL - 按集團配置
    # 格式: /line-bot/<company_code>/webhook/ (支援有無結尾斜線)
    path('line-bot/<str:company_code>/webhook/', views.line_webhook, name='line_webhook'),
    path('line-bot/<str:company_code>/webhook', views.line_webhook, name='line_webhook_no_slash'),
    
    # LINE LIFF 網頁應用
    path('liff/<str:company_code>/', views.liff_app, name='liff_app'),
    path('liff/<str:company_code>/login/', views.liff_login, name='liff_login'),
    path('liff/<str:company_code>/clear-data/', views.clear_local_data, name='clear_local_data'),
    path('liff/<str:company_code>/send-activation/', views.send_activation_message, name='send_activation_message'),
    path('liff/<str:company_code>/trigger-activation/', views.trigger_activation_postback, name='trigger_activation_postback'),
    path('liff/<str:company_code>/send-quick-reply/', views.send_quick_reply_message, name='send_quick_reply_message'),
    path('liff/<str:company_code>/booking/', views.liff_booking, name='liff_booking'),
    path('liff/<str:company_code>/appointments/', views.liff_appointments, name='liff_appointments'),
    path('liff/<str:company_code>/appointments/<int:appointment_id>/ics/', views.appointment_ics, name='liff_appointment_ics'),
    path('liff/<str:company_code>/profile/', views.liff_profile, name='liff_profile'),
    path('liff/<str:company_code>/topup/', views.liff_topup, name='liff_topup'),
    path('liff/<str:company_code>/auth-required/', views.liff_auth_required, name='liff_auth_required'),
    path('liff/<str:company_code>/verify-token/', views.verify_liff_token, name='verify_liff_token'),
    path('liff/<str:company_code>/clear-cache/', views.liff_clear_cache, name='liff_clear_cache'),
    path('liff/<str:company_code>/smart-redirect/', views.liff_smart_redirect, name='liff_smart_redirect'),
    
    # LIFF 管理頁面
    path('admin/liff-management/', views.liff_management_admin, name='liff_management_admin'),
    
    # LINE Bot 管理頁面 (傳入 company_code)
    path('<str:company_code>/admin/line-bot/', views.line_bot_dashboard, name='line_bot_dashboard'),
    path('<str:company_code>/admin/line-bot/<str:branch_code>/config/', views.line_bot_config, name='line_bot_config'),
    path('<str:company_code>/admin/line-bot/<str:branch_code>/users/', views.line_bot_users, name='line_bot_users'),
    path('<str:company_code>/admin/line-bot/<str:branch_code>/messages/', views.line_bot_messages, name='line_bot_messages'),
    path('<str:company_code>/admin/line-bot/<str:branch_code>/appointments/', views.line_bot_appointments, name='line_bot_appointments'),
    path('<str:company_code>/admin/line-bot/<str:branch_code>/toggle-bot-status/', views.toggle_bot_status, name='toggle_bot_status'),
    path('<str:company_code>/admin/line-bot/<str:branch_code>/broadcast/', views.send_broadcast_message, name='send_broadcast_message'),
    
    # 新增：前端管理功能路由 (取代 Django Admin)
    path('<str:company_code>/admin/line-bot/auto-reply/list/', views.auto_reply_list, name='auto_reply_list'),
    path('<str:company_code>/admin/line-bot/auto-reply/add/', views.auto_reply_edit, name='auto_reply_add'),
    path('<str:company_code>/admin/line-bot/auto-reply/edit/<int:rule_id>/', views.auto_reply_edit, name='auto_reply_edit'),
    path('<str:company_code>/admin/line-bot/auto-reply/delete/<int:rule_id>/', views.auto_reply_delete, name='auto_reply_delete'),
    path('<str:company_code>/admin/line-bot/menu-config/', views.menu_config_edit, name='menu_config_edit'),
    path('<str:company_code>/admin/line-bot/rich-menu/', views.rich_menu_list, name='rich_menu_list'),
    path('<str:company_code>/admin/line-bot/rich-menu/add/', views.rich_menu_edit, name='rich_menu_add'),
    path('<str:company_code>/admin/line-bot/rich-menu/edit/<int:menu_id>/', views.rich_menu_edit, name='rich_menu_edit'),
    path('<str:company_code>/admin/line-bot/rich-menu/areas/<int:menu_id>/', views.rich_menu_areas, name='rich_menu_areas'),
    path('<str:company_code>/admin/line-bot/liff/', views.liff_config, name='liff_config'),
    
    # 定時訊息管理 (新前端)
    path('<str:company_code>/admin/line-bot/scheduled-message/list/', views.scheduled_message_list, name='scheduled_message_list'),
    path('<str:company_code>/admin/line-bot/scheduled-message/add/', views.scheduled_message_edit, name='scheduled_message_add'),
    path('<str:company_code>/admin/line-bot/scheduled-message/edit/<int:message_id>/', views.scheduled_message_edit, name='scheduled_message_edit'),
    
    # 注意：定時訊息管理功能已整合到Django Admin後台
    # 訪問 http://localhost:8000/admin/ 進行管理
]
