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

    


campaign_name = "Teste API Meta"
adset_name = "Teste API Meta AdSet"
ad_name = "Teste API Meta Ad"   


app_id = os.getenv("META_APP_ID")
app_secret = os.getenv("META_APP_SECRET")
access_token = os.getenv("META_ACCESS_TOKEN")
ad_account_id = os.getenv("META_SELECTED_ACCOUNT_ID")  # Exemplo: 'act_1234567890'
if not all([app_id, app_secret, access_token, ad_account_id]):
    raise ValueError("Por favor, defina todas as variáveis de ambiente necessárias no arquivo .env")

FacebookAdsApi.init(app_id, app_secret, access_token)   
api = FacebookAdsApi.get_default_api()
print(f"API Initialized: {api is not None}")
print(f"Using Ad Account ID: {ad_account_id}")

class TestAdAccountIntegration(unittest.TestCase):

    def setUp(self):
        """Set up the test environment."""
        load_dotenv()
        # Set up your Facebook App credentials
        app_id = os.getenv("META_APP_ID")
        app_secret = os.getenv("META_APP_SECRET")
        access_token = os.getenv("META_ACCESS_TOKEN")
        self.ad_account_id = os.getenv("META_SELECTED_ACCOUNT_ID")

        self.assertIsNotNone(app_id, "APP_ID not found in .env")
        self.assertIsNotNone(app_secret, "APP_SECRET not found in .env")
        self.assertIsNotNone(access_token, "ACCESS_TOKEN not found in .env")
        self.assertIsNotNone(self.ad_account_id, "AD_ACCOUNT_ID not found in .env")

        # Initialize the Facebook Ads API
        FacebookAdsApi.init(app_id, app_secret, access_token)
        
        self.api = FacebookAdsApi.get_default_api()
        print(f"API Initialized: {self.api is not None}")
        print(f"Using Ad Account ID: {self.ad_account_id}")


    def test_create_and_delete_campaign(self):
        """Tests creating and then deleting a campaign."""
        print("\n----- Running test_create_and_delete_campaign ----- ")
        try:
            ad_account = AdAccount(self.ad_account_id)

            # Define campaign parameters
            campaign_params = {
                'name': 'Test Integration Campaign',
                'objective': 'OUTCOME_TRAFFIC',
                'status': 'PAUSED',
                'special_ad_categories': [],
            }
            
            print(f"Creating campaign with params: {campaign_params}")
            campaign = ad_account.create_campaign(params=campaign_params)
            self.assertIsNotNone(campaign)
            self.assertIn('id', campaign)
            campaign_id = campaign.get_id()
            print(f"Successfully created campaign with ID: {campaign_id}")

            # Verify the campaign details
            created_campaign = Campaign(campaign_id)
            created_campaign.remote_read(fields=[Campaign.Field.name])
            self.assertEqual(created_campaign[Campaign.Field.name], campaign_params['name'])
            print(f"Verified campaign name: {created_campaign[Campaign.Field.name]}")

        finally:()


        