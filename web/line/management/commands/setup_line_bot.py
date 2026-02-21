from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import Branch
from line.models import LineBotConfig
import os

class Command(BaseCommand):
    help = '設置LINE Bot配置'

    def add_arguments(self, parser):
        parser.add_argument('--branch-code', type=str, required=True, help='分店代碼')
        parser.add_argument('--channel-id', type=str, required=True, help='LINE Channel ID')
        parser.add_argument('--channel-secret', type=str, required=True, help='LINE Channel Secret')
        parser.add_argument('--access-token', type=str, required=True, help='LINE Access Token')
        parser.add_argument('--webhook-url', type=str, required=True, help='LINE Webhook URL')
        parser.add_argument('--bot-name', type=str, help='Bot名稱')

    def handle(self, *args, **options):
        try:
            # 獲取分店
            branch = Branch.objects.get(code=options['branch_code'])
            
            # 創建或更新LINE Bot配置
            config, created = LineBotConfig.objects.get_or_create(
                company=branch.company,
                defaults={
                    'bot_name': options.get('bot_name', f'{branch.name}Bot'),
                    'channel_id': options['channel_id'],
                    'channel_secret': options['channel_secret'],
                    'access_token': options['access_token'],
                    'webhook_url': options['webhook_url'],
                    'is_active': True
                }
            )
            
            if not created:
                # 更新現有配置
                config.bot_name = options.get('bot_name', config.bot_name)
                config.channel_id = options['channel_id']
                config.channel_secret = options['channel_secret']
                config.access_token = options['access_token']
                config.webhook_url = options['webhook_url']
                config.is_active = True
                config.save()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ LINE Bot配置已設置完成！\n'
                    f'分店: {branch.name}\n'
                    f'Bot名稱: {config.bot_name}\n'
                    f'Channel ID: {config.channel_id}\n'
                    f'Webhook URL: {config.webhook_url}\n'
                    f'LINE Bot Webhook端點: {config.webhook_url}line-bot/{branch.code}/webhook/'
                )
            )
            
        except Branch.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'❌ 分店代碼 "{options["branch_code"]}" 不存在')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ 設置失敗: {str(e)}')
            )