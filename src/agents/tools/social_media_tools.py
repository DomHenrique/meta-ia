"""
Social Media tools for the marketing agency agents
"""

from typing import Dict, Any, List, Optional
import logging
import requests
import json
from src.api.meta_ads_api import MetaAdsAPI


class SocialMediaTool:
    """Ferramenta para gerenciar postagens em mídias sociais"""
    
    def __init__(self, meta_api: MetaAdsAPI):
        self.meta_api = meta_api
        self.logger = logging.getLogger(__name__)
    
    def publish_post(self, page_id: str, access_token: str, message: str) -> Optional[str]:
        """Publica uma postagem de texto em uma página do Facebook"""
        try:
            url = f"https://graph.facebook.com/{page_id}/feed"
            params = {
                "message": message,
                "access_token": access_token,
            }
            
            response = requests.post(url, params=params)
            
            if response.status_code == 200:
                post_id = response.json().get('id')
                self.logger.info(f"Posted message to page {page_id} with post ID {post_id}")
                return post_id
            else:
                self.logger.error(f"Error posting message to page {page_id}: {response.json()}")
                return None
        except Exception as e:
            self.logger.error(f"Error publishing post: {e}")
            return None
    
    def publish_post_with_image(self, page_id: str, access_token: str, message: str, image_path: str) -> Optional[str]:
        """Publica uma postagem com imagem em uma página do Facebook"""
        try:
            url = f"https://graph.facebook.com/{page_id}/photos"
            params = {
                "message": message,
                "access_token": access_token,
            }
            
            with open(image_path, "rb") as image_file:
                files = {
                    "source": image_file,
                }
                
                response = requests.post(url, data=params, files=files)
                
                if response.status_code == 200:
                    post_id = response.json().get('id')
                    self.logger.info(f"Posted image to page {page_id} with post ID {post_id}")
                    return post_id
                else:
                    self.logger.error(f"Error posting image to page {page_id}: {response.text}")
                    return None
        except Exception as e:
            self.logger.error(f"Error publishing post with image: {e}")
            return None
    
    def get_post_details(self, page_id: str, access_token: str) -> List[Dict[str, Any]]:
        """Obtém detalhes das postagens de uma página do Facebook"""
        try:
            url = f'https://graph.facebook.com/v18.0/{page_id}/posts'
            params = {
                'access_token': access_token,
                'fields': 'id,message,created_time,likes.summary(true),comments.summary(true),shares',
                'limit': 100
            }
            
            response = requests.get(url, params=params)
            data = response.json()
            
            if 'data' in data:
                posts = data['data']
                post_details = []
                
                for post in posts:
                    post_data = {
                        "Post ID": post.get('id'),
                        "Message": post.get('message', 'No message'),
                        "Created Time": post.get('created_time'),
                        "Likes Count": post['likes']['summary']['total_count'],
                        "Comments Count": post['comments']['summary']['total_count'],
                        "Shares Count": post.get('shares', {}).get('count', 0)
                    }
                    post_details.append(post_data)
                
                self.logger.info(f"Retrieved {len(post_details)} posts from page {page_id}")
                return post_details
            else:
                self.logger.warning(f"No posts found for page {page_id}")
                return []
        except Exception as e:
            self.logger.error(f"Error getting post details: {e}")
            return []
    
    def export_post_details_to_json(self, page_id: str, access_token: str) -> Optional[str]:
        """Exporta detalhes das postagens para um arquivo JSON"""
        try:
            post_details = self.get_post_details(page_id, access_token)
            
            if post_details:
                filename = 'facebook_posts.json'
                with open(filename, 'w') as json_file:
                    json.dump(post_details, json_file, indent=4)
                
                self.logger.info(f"Exported post details to {filename}")
                return filename
            else:
                self.logger.warning("No post details to export")
                return None
        except Exception as e:
            self.logger.error(f"Error exporting post details to JSON: {e}")
            return None
    
    def get_user_details(self, access_token: str, user_id: str = "me") -> Optional[Dict[str, Any]]:
        """Obtém detalhes do usuário do Facebook"""
        try:
            graph_api_url = f'https://graph.facebook.com/v18.0/{user_id}'
            fields = 'id,name,email'
            params = {
                'fields': fields,
                'access_token': access_token
            }
            
            response = requests.get(graph_api_url, params=params)
            
            if response.status_code == 200:
                user_data = response.json()
                self.logger.info(f"Retrieved user details for user {user_id}")
                return user_data
            else:
                self.logger.error(f"Error fetching user data. Status code: {response.status_code}")
                return None
        except Exception as e:
            self.logger.error(f"Error getting user details: {e}")
            return None


# Instância global da ferramenta
social_media_tool: Optional[SocialMediaTool] = None


def initialize_social_media_tool(meta_api: MetaAdsAPI):
    """Inicializa a ferramenta global de mídias sociais"""
    global social_media_tool
    social_media_tool = SocialMediaTool(meta_api)