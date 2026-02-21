from django import forms
from .models import AutoReplyRule, MenuConfig, RichMenu, RichMenuArea
from .scheduled_message_models import ScheduledMessage

class AutoReplyRuleForm(forms.ModelForm):
    class Meta:
        model = AutoReplyRule
        fields = ['name', 'trigger_type', 'trigger_content', 'reply_type', 'reply_content', 'reply_image', 'is_active', 'priority']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '例如：預約說明'}),
            'trigger_type': forms.Select(attrs={'class': 'form-select'}),
            'trigger_content': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': '關鍵字或正則表達式'}),
            'reply_type': forms.Select(attrs={'class': 'form-select'}),
            'reply_content': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': '回覆內容'}),
            'reply_image': forms.FileInput(attrs={'class': 'form-control'}),
            'priority': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class MenuConfigForm(forms.ModelForm):
    menu_items = forms.CharField(required=False, widget=forms.HiddenInput())
    
    class Meta:
        model = MenuConfig
        fields = ['menu_title', 'trigger_keywords', 'menu_items', 'is_active']
        widgets = {
            'menu_title': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'trigger_keywords': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '例如：選單,menu,主選單'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class RichMenuForm(forms.ModelForm):
    class Meta:
        model = RichMenu
        fields = ['name', 'chat_bar_text', 'menu_image', 'size_type', 'is_active', 'is_default']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'chat_bar_text': forms.TextInput(attrs={'class': 'form-control'}),
            'menu_image': forms.FileInput(attrs={'class': 'form-control'}),
            'size_type': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_default': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class RichMenuAreaForm(forms.ModelForm):
    class Meta:
        model = RichMenuArea
        fields = ['name', 'action_type', 'x', 'y', 'width', 'height', 'action_data', 'action_text', 'action_uri']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'action_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'x': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'y': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'width': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'height': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'action_data': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'action_text': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'action_uri': forms.URLInput(attrs={'class': 'form-control form-control-sm'}),
        }

class ScheduledMessageForm(forms.ModelForm):
    class Meta:
        model = ScheduledMessage
        fields = ['name', 'message_type', 'message_content', 'send_time', 'target_all_users']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'message_type': forms.Select(attrs={'class': 'form-select'}),
            'message_content': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'send_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'target_all_users': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
