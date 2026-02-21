from django.core.management.base import BaseCommand
from django.conf import settings
from line.models import ReplyImage, AutoReplyRule


class Command(BaseCommand):
    help = '批量更新所有圖片 URL 為當前的 BASE_URL'

    def add_arguments(self, parser):
        parser.add_argument(
            '--base-url',
            type=str,
            help='指定新的 BASE_URL（如果不指定則使用 settings.BASE_URL）',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='只顯示將要更新的內容，不實際執行',
        )

    def handle(self, *args, **options):
        # 取得 BASE_URL
        if options['base_url']:
            base_url = options['base_url'].rstrip('/')
        else:
            base_url = getattr(settings, 'BASE_URL', 'http://localhost:8000').rstrip('/')
        
        self.stdout.write(f'使用 BASE_URL: {base_url}')
        
        # 更新 ReplyImage
        reply_images = ReplyImage.objects.filter(image__isnull=False)
        self.stdout.write(f'\n找到 {reply_images.count()} 個回覆圖片需要更新')
        
        for img in reply_images:
            try:
                if img.image and img.image.url:
                    old_url = img.image_url
                    new_url = f"{base_url}{img.image.url}"
                    
                    if options['dry_run']:
                        self.stdout.write(f'[DRY RUN] {img.name}:')
                        self.stdout.write(f'  舊 URL: {old_url}')
                        self.stdout.write(f'  新 URL: {new_url}')
                    else:
                        img.image_url = new_url
                        img.save()
                        self.stdout.write(
                            self.style.SUCCESS(f'✅ 更新 {img.name}: {new_url}')
                        )
                else:
                    self.stdout.write(f'⚠️ 跳過 {img.name}：沒有關聯的檔案')
            except Exception as e:
                self.stdout.write(f'❌ 更新 {img.name} 失敗: {str(e)}')
        
        # 更新 AutoReplyRule
        auto_rules = AutoReplyRule.objects.filter(reply_image__isnull=False)
        self.stdout.write(f'\n找到 {auto_rules.count()} 個自動回覆規則需要更新')
        
        for rule in auto_rules:
            try:
                if rule.reply_image and rule.reply_image.url:
                    old_url = rule.reply_image_url
                    new_url = f"{base_url}{rule.reply_image.url}"
                    
                    if options['dry_run']:
                        self.stdout.write(f'[DRY RUN] {rule.name}:')
                        self.stdout.write(f'  舊 URL: {old_url}')
                        self.stdout.write(f'  新 URL: {new_url}')
                    else:
                        rule.reply_image_url = new_url
                        rule.save()
                        self.stdout.write(
                            self.style.SUCCESS(f'✅ 更新 {rule.name}: {new_url}')
                        )
                else:
                    self.stdout.write(f'⚠️ 跳過 {rule.name}：沒有關聯的檔案')
            except Exception as e:
                self.stdout.write(f'❌ 更新 {rule.name} 失敗: {str(e)}')
        
        if options['dry_run']:
            self.stdout.write('\n🔍 這是預覽模式，沒有實際更新。使用 --dry-run=False 來執行實際更新。')
        else:
            self.stdout.write(
                self.style.SUCCESS('\n🎉 所有圖片 URL 更新完成！')
            )
