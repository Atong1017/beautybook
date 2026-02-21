"""
LINE Bot 相關服務
"""
import requests
import json
import logging
from django.conf import settings
from linebot import LineBotApi
from .models import LineBotConfig, RichMenu, RichMenuArea

logger = logging.getLogger(__name__)


class RichMenuService:
    """Rich Menu 管理服務"""
    
    def __init__(self, company):
        self.company = company
        try:
            self.bot_config = LineBotConfig.objects.get(company=company, is_active=True)
            self.line_bot_api = LineBotApi(self.bot_config.access_token)
            self.channel_access_token = self.bot_config.access_token
        except LineBotConfig.DoesNotExist:
            raise Exception(f"找不到 {company.name} 的 LINE Bot 配置")
    
    def create_rich_menu(self, rich_menu, image_url=None):
        """建立或更新 Rich Menu 到 LINE"""
        try:
            # 檢查是否已經存在於 LINE
            if rich_menu.line_rich_menu_id:
                logger.info(f"Rich Menu {rich_menu.name} 已存在於 LINE (ID: {rich_menu.line_rich_menu_id})，將先刪除再重新建立")
                try:
                    # 先刪除舊的 Rich Menu（直接使用 ID）
                    self._delete_rich_menu_by_id(rich_menu.line_rich_menu_id)
                    logger.info(f"已刪除舊的 Rich Menu: {rich_menu.line_rich_menu_id}")
                except Exception as e:
                    logger.warning(f"刪除舊 Rich Menu 失敗: {str(e)}，繼續建立新的")
                
                # 清除舊的 ID
                rich_menu.line_rich_menu_id = None
                rich_menu.save()
            
            # 1. 建立 Rich Menu 結構
            rich_menu_data = self._build_rich_menu_data(rich_menu)
            
            # 2. 呼叫 LINE API 建立 Rich Menu
            url = 'https://api.line.me/v2/bot/richmenu'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.post(url, headers=headers, data=json.dumps(rich_menu_data))
            
            if response.status_code == 200:
                result = response.json()
                rich_menu_id = result['richMenuId']
                
                # 3. 上傳圖片
                if image_url:
                    # 使用外部圖片 URL（直接傳入 URL）
                    self._upload_rich_menu_image(rich_menu_id, image_url)
                elif rich_menu.menu_image:
                    # 使用本地圖片
                    with open(f"media/{rich_menu.menu_image}", 'rb') as f:
                        image_data = f.read()
                    self._upload_rich_menu_image(rich_menu_id, image_data)
                elif rich_menu.menu_image_url:
                    # 使用圖片 URL（直接傳入 URL）
                    self._upload_rich_menu_image(rich_menu_id, rich_menu.menu_image_url)
                
                # 4. 更新資料庫
                rich_menu.line_rich_menu_id = rich_menu_id
                rich_menu.save()
                
                logger.info(f"成功建立 Rich Menu: {rich_menu.name} (ID: {rich_menu_id})")
                return rich_menu_id
            else:
                error_msg = f"LINE API 錯誤: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"建立 Rich Menu 失敗: {str(e)}")
            raise
    
    def _build_rich_menu_data(self, rich_menu):
        """建立 Rich Menu 資料結構"""
        # 建立互動區域
        areas = []
        for area in rich_menu.areas.filter(is_active=True).order_by('sort_order'):
            areas.append(area.action_json)
        
        rich_menu_data = {
            "size": {
                "width": rich_menu.width,
                "height": rich_menu.height
            },
            "selected": True,
            "name": rich_menu.name,
            "chatBarText": rich_menu.chat_bar_text,
            "areas": areas
        }
        
        return rich_menu_data
    
    def _upload_rich_menu_image(self, rich_menu_id, image_data):
        """上傳 Rich Menu 圖片"""
        try:
            # image_data 應該是 bytes 資料
            if isinstance(image_data, str):
                # 如果傳入的是 URL 字串，下載圖片
                if image_data.startswith('http'):
                    image_response = requests.get(image_data, timeout=30)
                    if image_response.status_code != 200:
                        raise Exception(f"無法下載圖片: {image_data}")
                    image_data = image_response.content
                    content_type = image_response.headers.get('content-type', 'image/jpeg')
                else:
                    raise Exception("不支援的圖片來源格式")
            else:
                # 直接使用 bytes 資料
                content_type = 'image/jpeg'  # 預設類型
            
            # 上傳到 LINE
            url = f'https://api-data.line.me/v2/bot/richmenu/{rich_menu_id}/content'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
                'Content-Type': content_type
            }
            
            response = requests.post(url, headers=headers, data=image_data)
            
            if response.status_code != 200:
                error_msg = f"上傳圖片失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
            logger.info(f"成功上傳 Rich Menu 圖片: {rich_menu_id}")
            
        except Exception as e:
            logger.error(f"上傳 Rich Menu 圖片失敗: {str(e)}")
            raise
    
    def set_default_rich_menu(self, rich_menu_id):
        """設定預設 Rich Menu"""
        try:
            # 支援傳入 rich_menu 物件或 rich_menu_id 字串
            if hasattr(rich_menu_id, 'line_rich_menu_id'):
                # 傳入的是 rich_menu 物件
                rich_menu = rich_menu_id
                line_rich_menu_id = rich_menu.line_rich_menu_id
                if not line_rich_menu_id:
                    raise Exception("Rich Menu 尚未同步到 LINE")
            else:
                # 傳入的是 rich_menu_id 字串
                line_rich_menu_id = rich_menu_id
                rich_menu = RichMenu.objects.filter(
                    company=self.company, 
                    line_rich_menu_id=line_rich_menu_id
                ).first()
                if not rich_menu:
                    raise Exception(f"找不到對應的 Rich Menu: {line_rich_menu_id}")
            
            # 首先確保圖片已上傳
            try:
                # 嘗試下載圖片來檢查是否已上傳
                self.download_rich_menu_image(line_rich_menu_id)
                logger.info(f"Rich Menu 圖片已存在: {line_rich_menu_id}")
            except:
                # 圖片不存在，需要重新上傳
                logger.warning(f"Rich Menu 圖片不存在，重新上傳: {line_rich_menu_id}")
                if rich_menu.menu_image:
                    # 使用本地圖片
                    with open(f"/app/media/{rich_menu.menu_image}", 'rb') as f:
                        image_data = f.read()
                    self._upload_rich_menu_image(line_rich_menu_id, image_data)
                elif rich_menu.menu_image_url:
                    # 使用外部圖片 URL（直接傳入 URL）
                    self._upload_rich_menu_image(line_rich_menu_id, rich_menu.menu_image_url)
                else:
                    raise Exception("沒有可用的圖片來源")
            
            url = f'https://api.line.me/v2/bot/user/all/richmenu/{line_rich_menu_id}'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.post(url, headers=headers)
            
            if response.status_code == 200:
                # 更新資料庫狀態
                RichMenu.objects.filter(company=self.company, is_default=True).update(is_default=False)
                rich_menu.is_default = True
                rich_menu.save()
                
                logger.info(f"成功設定預設 Rich Menu: {rich_menu.name}")
            else:
                error_msg = f"設定預設 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"設定預設 Rich Menu 失敗: {str(e)}")
            raise
    
    def delete_rich_menu(self, rich_menu):
        """刪除 Rich Menu"""
        try:
            if not rich_menu.line_rich_menu_id:
                raise Exception("Rich Menu 尚未同步到 LINE")
            
            # 呼叫內部方法刪除
            self._delete_rich_menu_by_id(rich_menu.line_rich_menu_id)
            
            # 清除資料庫中的 LINE ID
            rich_menu.line_rich_menu_id = None
            rich_menu.is_default = False
            rich_menu.save()
            
            logger.info(f"成功刪除 Rich Menu: {rich_menu.name}")
                
        except Exception as e:
            logger.error(f"刪除 Rich Menu 失敗: {str(e)}")
            raise
    
    def _delete_rich_menu_by_id(self, rich_menu_id):
        """直接使用 ID 刪除 Rich Menu"""
        url = f'https://api.line.me/v2/bot/richmenu/{rich_menu_id}'
        headers = {
            'Authorization': f'Bearer {self.channel_access_token}',
        }
        
        response = requests.delete(url, headers=headers)
        
        if response.status_code == 200:
            logger.info(f"成功從 LINE 刪除 Rich Menu: {rich_menu_id}")
        else:
            error_msg = f"從 LINE 刪除 Rich Menu 失敗: {response.status_code} - {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
    
    def get_rich_menu_list(self):
        """取得 LINE 上的 Rich Menu 列表"""
        try:
            url = 'https://api.line.me/v2/bot/richmenu/list'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                return response.json()
            else:
                error_msg = f"取得 Rich Menu 列表失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"取得 Rich Menu 列表失敗: {str(e)}")
            raise
    
    def set_user_rich_menu(self, user_id, rich_menu_id):
        """為特定用戶設定 Rich Menu"""
        try:
            url = f'https://api.line.me/v2/bot/user/{user_id}/richmenu/{rich_menu_id}'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.post(url, headers=headers)
            
            if response.status_code == 200:
                logger.info(f"成功為用戶 {user_id} 設定 Rich Menu: {rich_menu_id}")
            else:
                error_msg = f"為用戶設定 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"為用戶設定 Rich Menu 失敗: {str(e)}")
            raise
    
    def unset_user_rich_menu(self, user_id):
        """移除特定用戶的 Rich Menu"""
        try:
            url = f'https://api.line.me/v2/bot/user/{user_id}/richmenu'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.delete(url, headers=headers)
            
            if response.status_code == 200:
                logger.info(f"成功移除用戶 {user_id} 的 Rich Menu")
            else:
                error_msg = f"移除用戶 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"移除用戶 Rich Menu 失敗: {str(e)}")
            raise
    
    def get_rich_menu_content(self, rich_menu_id):
        """獲取特定 Rich Menu 的詳細內容"""
        try:
            url = f'https://api.line.me/v2/bot/richmenu/{rich_menu_id}'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                logger.info(f"成功獲取 Rich Menu 內容: {rich_menu_id}")
                return response.json()
            else:
                error_msg = f"獲取 Rich Menu 內容失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"獲取 Rich Menu 內容失敗: {str(e)}")
            raise
    
    def download_rich_menu_image(self, rich_menu_id):
        """從 LINE 下載 Rich Menu 圖片"""
        try:
            url = f'https://api-data.line.me/v2/bot/richmenu/{rich_menu_id}/content'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                logger.info(f"成功下載 Rich Menu 圖片: {rich_menu_id}")
                return response.content
            else:
                error_msg = f"下載 Rich Menu 圖片失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"下載 Rich Menu 圖片失敗: {str(e)}")
            raise
    
    def get_user_rich_menu(self, user_id):
        """查看指定用戶的 Rich Menu ID"""
        try:
            url = f'https://api.line.me/v2/bot/user/{user_id}/richmenu'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                rich_menu_id = result.get('richMenuId')
                logger.info(f"用戶 {user_id} 的 Rich Menu ID: {rich_menu_id}")
                return rich_menu_id
            elif response.status_code == 404:
                logger.info(f"用戶 {user_id} 沒有設定 Rich Menu")
                return None
            else:
                error_msg = f"查詢用戶 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"查詢用戶 Rich Menu 失敗: {str(e)}")
            raise
    
    def bulk_link_rich_menu(self, user_ids, rich_menu_id):
        """為多個用戶同時設置 Rich Menu"""
        try:
            url = 'https://api.line.me/v2/bot/richmenu/bulk/link'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'richMenuId': rich_menu_id,
                'userIds': user_ids
            }
            
            response = requests.post(url, headers=headers, data=json.dumps(data))
            
            if response.status_code == 200:
                logger.info(f"成功為 {len(user_ids)} 個用戶設置 Rich Menu: {rich_menu_id}")
            else:
                error_msg = f"批次設置 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"批次設置 Rich Menu 失敗: {str(e)}")
            raise
    
    def bulk_unlink_rich_menu(self, user_ids):
        """為多個用戶同時解除 Rich Menu 設置"""
        try:
            url = 'https://api.line.me/v2/bot/richmenu/bulk/unlink'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'userIds': user_ids
            }
            
            response = requests.post(url, headers=headers, data=json.dumps(data))
            
            if response.status_code == 200:
                logger.info(f"成功為 {len(user_ids)} 個用戶解除 Rich Menu 設置")
            else:
                error_msg = f"批次解除 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"批次解除 Rich Menu 失敗: {str(e)}")
            raise
    
    def get_default_rich_menu(self):
        """取得預設的 Rich Menu ID"""
        try:
            url = 'https://api.line.me/v2/bot/user/all/richmenu'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                rich_menu_id = result.get('richMenuId')
                logger.info(f"目前預設 Rich Menu ID: {rich_menu_id}")
                return rich_menu_id
            elif response.status_code == 404:
                logger.info("沒有設定預設 Rich Menu")
                return None
            else:
                error_msg = f"獲取預設 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"獲取預設 Rich Menu 失敗: {str(e)}")
            raise
    
    def unset_default_rich_menu(self):
        """取消預設的 Rich Menu"""
        try:
            url = 'https://api.line.me/v2/bot/user/all/richmenu'
            headers = {
                'Authorization': f'Bearer {self.channel_access_token}',
            }
            
            response = requests.delete(url, headers=headers)
            
            if response.status_code == 200:
                logger.info("成功取消預設 Rich Menu")
            else:
                error_msg = f"取消預設 Rich Menu 失敗: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"取消預設 Rich Menu 失敗: {str(e)}")
            raise
