import logging
import requests
from db_config import Checkout, Invoice

def get_notification_text(invoice, checkout):
    text = f"<b>Invoice #{invoice.order_id}</b>\n"
    text += f"<b>Payment:</b> {checkout.name}\n"
    text += f"<b>Payment system:</b> <code>{checkout.type}</code>\n"
    text += f"<b>Price:</b> <code>{invoice.price}</code>\n"
    text += f"<b>Telegram_id:</b> <code>{invoice.telegram_id}</code>\n"
    text += f"<b>Title: </b> {invoice.title}\n"
    text += f"<b>Extra_field:</b> <code>{invoice.extra_field}</code>\n"
    text += f"<b>Create date:</b> <code>{invoice.date_create}</code>\n"
    return text


def send_message(api_token, chat_id, order_id):
    try:
        invoice = Invoice.get_invoice(order_id)
        checkout = Checkout.get_checkout_by_id(invoice.checkout_id)
        text = get_notification_text(invoice, checkout)
        url = f"https://api.telegram.org/bot{api_token}/sendMessage"
        params = {
            "chat_id": chat_id,
            "text": text[:4096],
            "parse_mode": "HTML"
        }
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            return True
        else:
            logging.warning(f"Bot send message error: response: {response}")
            return False
    except Exception as e:
        logging.warning(f"Bot send message error: {e}")
        return False


if __name__ == "__main__":
    # api_token = "6118163347:AAE0OUCIcuwDptmEw0Nfr5env9aWu7Np6xU"
    # chat_id = "-1001928371475"  # Замените на ID чата, куда нужно отправить сообщение
    from Connection import api_token, chat_id
    send_message("6118163347:AAE0OUCIcuwDptmEw0Nfr5env9aWu7Np6xU", "-1001928371475", "uc47")