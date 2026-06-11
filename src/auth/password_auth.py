from simple_salesforce import Salesforce
from src.config import *

def connect_password_auth():

    sf = Salesforce(
        username=SF_USERNAME,
        password=SF_PASSWORD,
        security_token=SF_SECURITY_TOKEN,
        domain=SF_DOMAIN
    )

    return sf