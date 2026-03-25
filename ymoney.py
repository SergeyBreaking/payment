from yoomoney import Quickpay
from yoomoney import Client
from datetime import datetime, timedelta
from db_config import Invoice
from Connection import api_token, chat_id
from bot_notificator import send_message

class YooMoney:
    def __init__(self, receiver, token):
        self.receiver = receiver
        self.token = token
    
    def create_invoice(self, amount, invoice_id=None):
        quickpay = Quickpay(
            receiver=self.receiver,
            quickpay_form="shop",
            targets="Sponsor this project",
            paymentType="SB",
            sum=amount,
            label=invoice_id
            )
        return {'status': 'success', 'pay_url': quickpay.redirected_url, 'invoice_id': invoice_id}
    
    def get_history(self, order_ids_list):
        client = Client(self.token)
        current_date = datetime.now()
        one_month_ago = current_date - timedelta(days=30)
        history = client.operation_history(from_date=one_month_ago)
        
        for operation in history.operations:
            if operation.status == "success" and operation.label in order_ids_list:
                invoice = Invoice.get_invoice(operation.label)
                if invoice:
                    invoice = Invoice.update_invoice_field(invoice.id, 'status', True)
                    send_message(api_token, chat_id, invoice.order_id)

if __name__ == "__main__":
    YM = YooMoney("41001942160513", "41001942160513.9BDD6768D17DE77BE1F989879E344119B94978713009FC1A31A593F9D87552E608A4B4915C18F7426B7249327D0EEDC882461E06DD6F8ED2A3D64962E485B0E44165513A6728336D08E939FCC2F6729E9BAB220D033C79C95712A8484625B8B20F9AD0533472E91B87E68E399892E27DB25879A406A2352FB318C551F0900A53")
    YM.get_history()



# if __name__ == "__main__":
    # api_key = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpZCI6Njk4NCwiZXhwIjo4ODA4MTIwNTI5NX0.QUjEqLlHz-lySIJyvweRRQCfSnd0ehwEOqffPLF98-c"
    # shop_id = "QDRMO36eNFwdTl9O"

    # api = CryptoCloudAPI(api_key, shop_id)

    # invoice = api.create_invoice(shop_id, amount=200) #amount - сумма чека
    # print(invoice) #создать счет

    # invoice_id = invoice["invoice_id"]
    # invoice_info = api.get_invoice(invoice_id)
    # print(invoice_info) #получить информацию по счету
