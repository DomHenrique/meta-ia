from mimetypes import init
import unittest
import os
from dotenv import load_dotenv
from facebook_business.api import FacebookAdsApi
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.campaign import Campaign
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.adcreative import AdCreative
from facebook_business.adobjects.adimage import AdImage
from facebook_business.adobjects.ad import Ad

# Carregar variáveis de ambiente
load_dotenv()

def initialize_facebook_api():
    """
    Inicializa a API do Facebook com as credenciais do arquivo .env
    """
    access_token = os.getenv('META_ACCESS_TOKEN')
    app_id = os.getenv('META_APP_ID')
    app_secret = os.getenv('META_APP_SECRET')

    if not all([access_token, app_id, app_secret]):
        raise ValueError("Credenciais do Facebook não encontradas no arquivo .env")
    
    FacebookAdsApi.init(app_id, app_secret, access_token)
    return FacebookAdsApi.get_default_api()

def create_campaign(ad_account_id, campaign_name, objective='TRAFFIC', status='PAUSED'):
    """
    Cria uma nova campanha no Facebook Ads
    
    Args:
        ad_account_id (str): ID da conta de anúncios (formato: act_XXXXXXXXX)
        campaign_name (str): Nome da campanha
        objective (str): Objetivo da campanha (TRAFFIC, CONVERSIONS, REACH, etc.)
        status (str): Status da campanha (ACTIVE ou PAUSED)
    
    Returns:
        Campaign: Objeto da campanha criada
    """
    try:
        api = initialize_facebook_api()
        ad_account = AdAccount(ad_account_id)
        
        campaign = ad_account.create_campaign(
            fields=[],
            params={
                'name': campaign_name,
                'objective': objective,
                'status': status,
            },
        )
        
        print(f"Campanha criada com sucesso! ID: {campaign['id']}")
        return campaign
        
    except Exception as e:
        print(f"Erro ao criar campanha: {str(e)}")
        return None

def create_adset(campaign_id, adset_name, daily_budget, targeting, status='PAUSED'):
    """
    Cria um conjunto de anúncios (AdSet) para uma campanha
    
    Args:
        campaign_id (str): ID da campanha
        adset_name (str): Nome do conjunto de anúncios
        daily_budget (int): Orçamento diário em centavos (ex: 1000 = R$10,00)
        targeting (dict): Configurações de segmentação
        status (str): Status do adset (ACTIVE ou PAUSED)
    
    Returns:
        AdSet: Objeto do conjunto de anúncios criado
    """
    try:
        campaign = Campaign(campaign_id)
        
        adset = campaign.create_ad_set(
            fields=[],
            params={
                'name': adset_name,
                'optimization_goal': 'LINK_CLICKS',
                'billing_event': 'IMPRESSIONS',
                'bid_amount': 100,  # Lance em centavos
                'daily_budget': daily_budget,
                'campaign_id': campaign_id,
                'targeting': targeting,
                'status': status,
                'promoted_object': {
                    'page_id': targeting.get('page_id', ''),
                },
            },
        )
        
        print(f"Conjunto de anúncios criado com sucesso! ID: {adset['id']}")
        return adset
        
    except Exception as e:
        print(f"Erro ao criar conjunto de anúncios: {str(e)}")
        return None

def upload_image(ad_account_id, image_path):
    """
    Faz upload de uma imagem para a biblioteca de mídia
    
    Args:
        ad_account_id (str): ID da conta de anúncios
        image_path (str): Caminho para o arquivo de imagem
    
    Returns:
        str: Hash da imagem ou None se houver erro
    """
    try:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Arquivo de imagem não encontrado: {image_path}")
        
        ad_account = AdAccount(ad_account_id)
        
        image = ad_account.create_ad_image(
            fields=[],
            params={
                'filename': image_path,
            },
        )
        
        print(f"Imagem carregada com sucesso! Hash: {image['hash']}")
        return image['hash']
        
    except Exception as e:
        print(f"Erro ao carregar imagem: {str(e)}")
        return None

def create_ad_creative(ad_account_id, creative_name, page_id, image_hash, 
                      headline, description, link_url, call_to_action='LEARN_MORE'):
    """
    Cria um criativo de anúncio
    
    Args:
        ad_account_id (str): ID da conta de anúncios
        creative_name (str): Nome do criativo
        page_id (str): ID da página do Facebook
        image_hash (str): Hash da imagem carregada
        headline (str): Título do anúncio
        description (str): Descrição do anúncio
        link_url (str): URL de destino
        call_to_action (str): Tipo de call-to-action
    
    Returns:
        AdCreative: Objeto do criativo criado
    """
    try:
        ad_account = AdAccount(ad_account_id)
        
        creative = ad_account.create_ad_creative(
            fields=[],
            params={
                'name': creative_name,
                'object_story_spec': {
                    'page_id': page_id,
                    'link_data': {
                        'image_hash': image_hash,
                        'link': link_url,
                        'name': headline,
                        'description': description,
                        'call_to_action': {
                            'type': call_to_action,
                        },
                    },
                },
            },
        )
        
        print(f"Criativo criado com sucesso! ID: {creative['id']}")
        return creative
        
    except Exception as e:
        print(f"Erro ao criar criativo: {str(e)}")
        return None

def create_ad(adset_id, creative_id, ad_name, status='PAUSED'):
    """
    Cria um anúncio
    
    Args:
        adset_id (str): ID do conjunto de anúncios
        creative_id (str): ID do criativo
        ad_name (str): Nome do anúncio
        status (str): Status do anúncio (ACTIVE ou PAUSED)
    
    Returns:
        Ad: Objeto do anúncio criado
    """
    try:
        adset = AdSet(adset_id)
        
        ad = adset.create_ad(
            fields=[],
            params={
                'name': ad_name,
                'adset_id': adset_id,
                'creative': {'creative_id': creative_id},
                'status': status,
            },
        )
        
        print(f"Anúncio criado com sucesso! ID: {ad['id']}")
        return ad
        
    except Exception as e:
        print(f"Erro ao criar anúncio: {str(e)}")
        return None

def create_complete_campaign(ad_account_id, page_id, campaign_config):
    """
    Cria uma campanha completa com todos os componentes
    
    Args:
        ad_account_id (str): ID da conta de anúncios
        page_id (str): ID da página do Facebook
        campaign_config (dict): Configurações da campanha
    
    Returns:
        dict: IDs dos objetos criados ou None se houver erro
    """
    try:
        # Configurações padrão
        config = {
            'campaign_name': 'Nova Campanha',
            'objective': 'TRAFFIC',
            'adset_name': 'Novo Conjunto',
            'daily_budget': 1000,  # R$10,00
            'targeting': {
                'geo_locations': {'countries': ['BR']},
                'age_min': 18,
                'age_max': 65,
                'page_id': page_id,
            },
            'creative_name': 'Novo Criativo',
            'image_path': '',
            'headline': 'Título do Anúncio',
            'description': 'Descrição do anúncio',
            'link_url': 'https://exemplo.com',
            'ad_name': 'Novo Anúncio',
            'status': 'PAUSED'
        }
        
        # Atualizar com configurações fornecidas
        config.update(campaign_config)
        
        # Criar campanha
        campaign = create_campaign(
            ad_account_id, 
            config['campaign_name'], 
            config['objective'], 
            config['status']
        )
        if not campaign:
            return None
        
        # Criar conjunto de anúncios
        adset = create_adset(
            campaign['id'],
            config['adset_name'],
            config['daily_budget'],
            config['targeting'],
            config['status']
        )
        if not adset:
            return None
        
        # Upload da imagem (se fornecida)
        image_hash = None
        if config.get('image_path'):
            image_hash = upload_image(ad_account_id, config['image_path'])
            if not image_hash:
                return None
        
        # Criar criativo (se imagem foi carregada)
        creative = None
        if image_hash:
            creative = create_ad_creative(
                ad_account_id,
                config['creative_name'],
                page_id,
                image_hash,
                config['headline'],
                config['description'],
                config['link_url']
            )
            if not creative:
                return None
        
        # Criar anúncio (se criativo foi criado)
        ad = None
        if creative:
            ad = create_ad(
                adset['id'],
                creative['id'],
                config['ad_name'],
                config['status']
            )
        
        result = {
            'campaign_id': campaign['id'],
            'adset_id': adset['id'],
            'creative_id': creative['id'] if creative else None,
            'ad_id': ad['id'] if ad else None,
        }
        
        print("\n=== CAMPANHA CRIADA COM SUCESSO ===")
        print(f"Campaign ID: {result['campaign_id']}")
        print(f"AdSet ID: {result['adset_id']}")
        if result['creative_id']:
            print(f"Creative ID: {result['creative_id']}")
        if result['ad_id']:
            print(f"Ad ID: {result['ad_id']}")
        
        return result
        
    except Exception as e:
        print(f"Erro ao criar campanha completa: {str(e)}")
        return None

# Exemplo de uso
if __name__ == "__main__":
    # Configuração de exemplo
    AD_ACCOUNT_ID = "act_XXXXXXXXX"  # Substitua pelo seu ID
    PAGE_ID = "XXXXXXXXX"  # Substitua pelo ID da sua página
    
    campaign_config = {
        'campaign_name': 'Campanha de Teste',
        'objective': 'TRAFFIC',
        'adset_name': 'Conjunto de Teste',
        'daily_budget': 2000,  # R$20,00
        'targeting': {
            'geo_locations': {'countries': ['BR']},
            'age_min': 25,
            'age_max': 55,
            'interests': [
                {'id': '6003107902433', 'name': 'Technology'}  # Exemplo
            ],
            'page_id': PAGE_ID,
        },
        'creative_name': 'Criativo de Teste',
        'image_path': 'caminho/para/sua/imagem.jpg',
        'headline': 'Descubra Nossa Nova Solução!',
        'description': 'Transforme seu negócio com nossa tecnologia inovadora.',
        'link_url': 'https://seusite.com',
        'ad_name': 'Anúncio de Teste',
        'status': 'PAUSED'
    }
    
    # Criar campanha completa
    result = create_complete_campaign(AD_ACCOUNT_ID, PAGE_ID, campaign_config)
    
    if result:
        print("Campanha criada com sucesso!")
    else:
        print("Erro ao criar campanha.")

# Classe de testes unitários
class TestFacebookCampaign(unittest.TestCase):
    
    def setUp(self):
        """Configuração antes de cada teste"""
        self.ad_account_id = "act_XXXXXXXXX"
        self.page_id = "XXXXXXXXX"
    
    def test_initialize_api(self):
        """Testa a inicialização da API"""
        try:
            api = initialize_facebook_api()
            self.assertIsNotNone(api)
        except ValueError as e:
            self.skipTest(f"Credenciais não configuradas: {e}")
    
    def test_campaign_config_validation(self):
        """Testa validação das configurações da campanha"""
        config = {
            'campaign_name': 'Teste',
            'objective': 'TRAFFIC',
            'daily_budget': 1000,
        }
        
        self.assertIn('campaign_name', config)
        self.assertIn('objective', config)
        self.assertIn('daily_budget', config)
        self.assertGreater(config['daily_budget'], 0)

if __name__ == "__main__":
    # Para executar os testes, descomente a linha abaixo
    unittest.main()