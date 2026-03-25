import logging
import requests

class PayGateway:
    def __init__(self, api_key, shop_id):
        self.api_key = api_key
        self.shop_id = shop_id
        self.base_url = "https://api.pgateway.me"
        self.headers = {"Authorization": f"Bearer {self.api_key}", 'Content-Type': 'application/json'}
    
    def create_invoice(self, shop_id, amount, order_id=None, currency="RUB", tag=None, title_product='', img=''):
        url = f"{self.base_url}/orders/create"

        if not title_product:
            title_product = ''

        data = {"api_key": shop_id, "amount": amount, "order_id": order_id, "currency": currency, "tag": tag, "title": title_product, 'img': img}

        response = requests.post(url, headers=self.headers, json=data)
        response_json = response.json()  
        return {'status': 'success', 'pay_url': response_json["url"], 'invoice_id': tag}
    
    def get_invoice(self, uuid):
        url = f"{self.base_url}/invoice/info"
        data = {"uuid": uuid}
        response = requests.get(url, headers=self.headers, params=data)
        return response.json()  

if __name__ == "__main__":
    api_key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWJqZWN0Ijp7InVzZXJfaWQiOjZ9LCJ0eXBlIjoiYWNjZXNzIiwiZXhwIjo0ODU1Mzc2MDMwLCJpYXQiOjE3MDE3NzYwMzAsImp0aSI6IjMzZWI5NDIwLWY5OWMtNGI2Zi05MDdlLTE0Y2ZhZGUyZjRjMCJ9.3Ct2miOT8NSvU4ieUmcFnYljGVM9ptQGoIJnNgCU0so"
    shop_id = "5wfBi2gHdhPbQSyM9ZcUvhCdVcYQQh"

    api = PayGateway(api_key, shop_id)

    invoice = api.create_invoice(shop_id, amount=200) #amount - сумма чека
    print(invoice) #создать счет

    # invoice_id = invoice["invoice_id"]
    # invoice_info = api.get_invoice(invoice_id)
    # print(invoice_info) #получить информацию по счету
