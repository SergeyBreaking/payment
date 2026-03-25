from flask import Flask, request, jsonify, make_response
from flask_apscheduler import APScheduler
import re
import jwt
import json
import sched
import time
import threading
from datetime import datetime, timedelta, timezone
import psycopg2
from db_config import create_db_tables, Checkout, Invoice, Post
from prodamus import Prodamus
from cryptocloud import CryptoCloudAPI
from ymoney import YooMoney 
from freekassa import Merchant
from paygateway import PayGateway
from Connection import api_token, chat_id, spartak_chat_id
from bot_notificator import send_message
import logging
import traceback
import hmac, hashlib
import requests

create_db_tables()

app = Flask(__name__)

scheduler = APScheduler()

secret_key = "a3mPYJ98Vucfsce5An9Y8QAybB3utn5"

def send_post_to_tilda(order_id, platform):
    url = "http://80.89.239.246:3700/callback"
    my_str = f"{order_id}&{secret_key}"
    hash_object = hashlib.sha1(my_str.encode('utf-8'))
    sha1_hash = hash_object.hexdigest()
    data = {"order_id": order_id, "sha1_hash": sha1_hash, "payment_system": platform}
    # response = requests.post(url, json=data)
    print(data)
    headers = {'Content-Type': 'application/json'}
    response = requests.post(url, json=data, headers=headers)
    if response.status_code != 200:
        logging.error(str(response.text))
        return False
    return True

@app.route('/create_order', methods=['POST'])
def create_order():
    try:
        data = request.get_json()
        
        checkout_key = data.get('checkout_key')
        if checkout_key is None or not isinstance(checkout_key, str):
            return jsonify({'status': 'error', 'message': 'Invalid or missing checkout_key field'}), 400
        
        telegram_id = data.get('telegram_id')
        # if telegram_id is None or not isinstance(telegram_id, int):
        #     return jsonify({'status': 'error', 'message': 'Invalid or missing telegram_id field'}), 400

        price = data.get('price')
        if price is None or not isinstance(price, int):
            return jsonify({'status': 'error', 'message': 'Invalid or missing price field'}), 400

        customer_email = data.get('customer_email', 'noreply@gmail.com')
        if not customer_email: customer_email = 'noreply@gmail.com'

        customer_phone = data.get('customer_phone', '+70000000000')
        if not customer_phone: customer_phone = '+70000000000'

        title = data.get('title', 'Неопознанный товар')
        title_product = data.get('title_product', 'Неопознанный товар')
        # title = title.replace(" ", "_")
        img = data.get('img', '')

        source = data.get('source')
        extra_field = data.get('extra_field')

        checkout = Checkout.get_checkout_by_key(checkout_key)
        if not checkout:
            return jsonify({'status': 'error', 'message': f'Checkout with checkout_key = {checkout_key} not found'}), 404

        if price > 99999 or price < checkout.service_min_amount:
            return {'status': 'error', 'message': 'Price field is out of range'}, 400

        # print(checkout.type)
        if not (checkout.type == "prodamus"\
            or checkout.type == "cryptocloud"\
            or checkout.type == "yoomoney"\
            or checkout.type == "freekassa"\
            or checkout.type == "paygateway"):
            return {'status': 'error', 'message': 'The database contains an invalid Checkout value, please contact the administrator'}, 404


        invoice = Invoice.create_invoice(checkout.id, telegram_id, price, title, source=source, extra_field=extra_field)

        if checkout.type == "prodamus":
            order = Prodamus.create_invoice(checkout.service_key, checkout.service_url, f"uc{invoice.id}", price, customer_phone, customer_email, title)
        elif checkout.type == "cryptocloud":
            cca = CryptoCloudAPI(checkout.service_key, checkout.service_id)
            order = cca.create_invoice(checkout.service_id, amount=price)
        elif checkout.type == "yoomoney":
            YM = YooMoney(checkout.service_id, checkout.service_key)
            order = YM.create_invoice(amount=price, invoice_id=f"ym{invoice.id}")
        elif checkout.type == "freekassa":
            merchant = Merchant(shop_id=checkout.service_id,
                    secret1=checkout.service_secret_key,
                    secret2=checkout.service_secret_key_2,
                    api_key=checkout.service_key)
            invoice_id = f"fk{invoice.id}"
            payment_link = merchant.get_payment_form_url(amount=price, order_id=invoice_id, us_={'token':'token1',"token2":"token2"})
            order = {'status': 'success', 'pay_url': payment_link, 'invoice_id': invoice_id}
        elif checkout.type == "paygateway":
            PG = PayGateway(checkout.service_key, checkout.service_id)
            order = PG.create_invoice(checkout.service_id, amount=price, tag=f"pg{invoice.id}", title_product=title_product, img=img)

        logging.warning(str(order))
        status = order['status']
        if status is None or status != "success":
            return jsonify({'status': 'error', 'message': f'{order}'}), 400
        pay_url = order['pay_url']
        order_id = order['invoice_id']

        invoice = Invoice.update_invoice_field(invoice.id, 'order_id', order_id)
        
        return {'status': 'order create', 'order_id': order_id, 'url': pay_url}
    except Exception as e:
        logging.error(str(e))
        logging.error(traceback.format_exc())
        return jsonify({'status': 'error', 'message': str(e)}), 503   



# @app.route('/get_invoice_info', methods=['POST'])
# def get_invoice_info():
#     data = request.get_json()

#     if not data["secret_key"]:
#         return jsonify({'status': 'Отсутствует secret_key'})

#     if data["secret_key"] != str(hashlib.md5(str(SECRET_KEY).encode()).hexdigest()):
#         return jsonify({'status': 'key error'})

#     order_id = data["order_id"]
#     order = db.get_order_for_id(int(order_id))

#     if order == None:
#         return jsonify({'status': 'user not exists'})
#     else:
#         return jsonify({'status': 'success', 'order_title': str(order.title), 'order_status': str(order.status), 'order_price': str(order.append)})


@app.route('/prodamus_post', methods=['POST'])
def prodamus_post():
    data = request.form
    logging.warning(json.dumps(data))
    try:
        order_id = data.get("order_num")
        if not order_id:
            logging.error('order_id is not found')
            return jsonify({'status': 'error', 'message': f'order_id is not found'}), 404

        invoice = Invoice.get_invoice(order_id)
        if not invoice:
            logging.error('invoice is not found')
            return jsonify({'status': 'error', 'message': f'invoice is not found'}), 404

        invoice = Invoice.update_invoice_field(invoice.id, 'status', True)
        if not invoice:
            return jsonify("False"), 500

        send_message(api_token, chat_id, order_id)
        return jsonify("OK"), 200

    except Exception as e:
        logging.error(str(e))
        return jsonify({'status': 'error', 'message': str(e)}), 503


@app.route('/criptocloud_post', methods=['POST'])
def intensive_post():
    data = request.form
    logging.warning(json.dumps(data))
    try:
        status = data.get("status")
        order_id = data.get("invoice_id")
        token = data.get("token")

        
        if not order_id:
            return jsonify({'status': 'error', 'message': f'order_id is not found'}), 404

        invoice = Invoice.get_invoice(order_id)
        if not invoice:
            return jsonify({'status': 'error', 'message': f'order is not found'}), 404

        checkout = Checkout.get_checkout_by_id(invoice.checkout_id)
        if not checkout:
            return jsonify({'status': 'error', 'message': f'Checkout with checkout_key = {invoice.checkout_id} not found'}), 404
        try:
            jwt.decode(token, key=checkout.service_secret_key, algorithms=["HS256"])    
        except:
            response = make_response("signature failed", 400)
            return response

        if not status == "success":
            return jsonify({'status': 'error', 'message': f'status failed'}), 404
        invoice = Invoice.update_invoice_field(invoice.id, 'status', True)
        if not invoice:
            return jsonify({'status': 'error', 'message': f'invoice is not found'}), 404

        send_message(api_token, chat_id, order_id)
        return jsonify("OK"), 200

    except Exception as e:
        logging.error(str(e))
        return jsonify({'status': 'error', 'message': str(e)}), 503

@app.route('/yoocassa_post', methods=['POST'])
def handle_notification():
    data = request.form
    logging.warning(data)
    logging.warning(json.dumps(data))
    try:
        notification_type = request.form.get('notification_type') #Тип уведомления
        amount = request.form.get('amount') #Сумма счета
        datetime = request.form.get('datetime') #Дата и время уведомления
        codepro = request.form.get('codepro')
        sender = request.form.get('sender') #Идентификатор отправителя
        sha1_hash = request.form.get('sha1_hash') #Хэш-сумма уведомления
        operation_id = request.form.get('operation_id') #Идентификатор операции
        currency = request.form.get('currency') #код валюты
        label = request.form.get('label')
        # bill_id = request.form.get('bill_id') #Идентификатор счета
        # test_notification = request.form.get('test_notification')
        # operation_label = request.form.get('operation_label') #Метка операции

        invoice = Invoice.get_invoice(label)
        if not invoice:
            logging.error('invoice is not found')
            return jsonify({'status': 'error', 'message': f'invoice is not found'}), 404

        checkout = Checkout.get_checkout_by_id(invoice.checkout_id)
        notification_secret = checkout.service_secret_key
        parameters_string = f"{notification_type}&{operation_id}&{amount}&{currency}&{datetime}&{sender}&{codepro}&{notification_secret}&{label}"
        hash_object = hashlib.sha1(parameters_string.encode('utf-8'))
        sha1_hash_ = hash_object.hexdigest()
        if sha1_hash != sha1_hash_:
            logging.error('sha1_hash not correct')
            print(sha1_hash_)
            return jsonify({'status': 'error', 'message': f'sha1_hash not correct'}), 404
        invoice = Invoice.update_invoice_field(invoice.id, 'status', True)
        if not invoice:
            return jsonify({'status': 'error', 'message': f'invoice is not found'}), 404

        send_message(api_token, chat_id, label)
        return jsonify("OK"), 200

    except Exception as e:
        logging.error(str(e))
        return jsonify({'status': 'error', 'message': str(e)}), 503

@app.route('/freecassa_post', methods=['GET', 'POST'])
def freecassa_post():
    request_data = request.get_data()  # Получаем данные из запроса
    logging.error(f"Received POST data: {request_data}")
    try:
        request_data = request.form
        shop_id = request_data.get('MERCHANT_ID')
        amount = request_data.get('AMOUNT')
        freekassa_id = request_data.get('intid')
        payment_id = request_data.get('MERCHANT_ORDER_ID')
        email = request_data.get('P_EMAIL')
        phone = request_data.get('P_PHONE')
        currency_id = request_data.get('CUR_ID')
        sing = request_data.get('SIGN')
        payer_account = request_data.get('payer_account')
        tax = request_data.get('commission')
        additional_parameters = {key: val for key, val in request_data.items() if 'us_' in key}

        invoice = Invoice.get_invoice(payment_id)
        checkout = Checkout.get_checkout_by_id(invoice.checkout_id)
        secret2 = checkout.service_secret_key_2
        if not hashlib.md5(f'{shop_id}:{amount}:{secret2}:{payment_id}'.encode()).hexdigest() == sing:
            return jsonify("Invalid signature"), 500
        invoice = Invoice.update_invoice_field(invoice.id, 'status', True)
        if not invoice:
            return jsonify({'status': 'error', 'message': f'invoice is not found'}), 404

        send_message(api_token, chat_id, payment_id)
        return 'YES', 200
        
    except Exception as e:
        logging.error(str(e))
        return jsonify({'status': 'error', 'message': str(e)}), 503

@app.route('/paygateway_post', methods=['GET', 'POST'])
def paygateway_post():
    data = request.get_json()  # Получаем данные из запроса
    logging.error(f"Received POST data: {data}")
    try:
        status = data.get('status')
        order_id = data.get('order_id')
        buyer_email = data.get('buyer_email')
        amount = data.get('amount')
        currency = data.get('currency')
        user_tag = data.get('user_tag')
        sha1_hash = data.get('sha1_hash')


        invoice = Invoice.get_invoice(user_tag)
        checkout = Checkout.get_checkout_by_id(invoice.checkout_id)
        service_secret_key = checkout.service_secret_key
        parameters_string = f"{order_id}&{buyer_email}&{amount}&{user_tag}&{currency}&{service_secret_key}"
        hash_object = hashlib.sha1(parameters_string.encode('utf-8'))
        my_sha1_hash = hash_object.hexdigest()
        if not sha1_hash == my_sha1_hash:
            logging.error(f"Invalid sha1_hash signature, {my_sha1_hash}")
            return jsonify("Invalid signature"), 500

        invoice = Invoice.update_invoice_field(invoice.id, 'status', True)
        if not invoice:
            return jsonify({'status': 'error', 'message': f'invoice is not found'}), 404

        send_message(api_token, chat_id, order_id=user_tag)
        return 'YES', 200
        
    except Exception as e:
        logging.error(str(e))
        logging.error(traceback.format_exc())
        return jsonify({'status': 'error', 'message': str(e)}), 503

@app.route('/test', methods=['GET', 'POST'])
def process_request():
    request_data = request.get_data()  # Получаем данные из запроса

    logging.error(f"Received POST data: {request_data}")

    return jsonify("OK"), 200


@app.route('/get_checkout_list', methods=['POST'])
def get_checkout_list():
    data = request.get_json()
    owner =  data.get('owner')
    print(owner)
    if not owner:
        return jsonify({'status': 'error', 'message': f'owner is not found'}), 404
    checkouts = Checkout.get_checkouts_by_owner(owner)
    if not checkouts:
        return jsonify({'status': 'error', 'message': f'Not found records in database'}), 404
    checkout_dict = {}
    for checkout in checkouts:
        checkout_dict[f"{checkout.type}_key"] = checkout.checkout_key
    print(checkout_dict)
    return checkout_dict, 200



@scheduler.task('interval', id='scheduler_task', seconds=20, max_instances=1)
def scheduler_task():
    try:
        change_invoice_status()
    except Exception as e:
        logging.warning(e)
    result = check_invoices()
    if result is not None:
        logging.warning(result)

def change_invoice_status():
    checkouts = Checkout.get_checkouts_by_type("yoomoney")
    for checkout in checkouts:
        # print(checkout.name)
        if checkout.id == 7:
            order_ids_list = Invoice.get_invoices_by_checkout_id(checkout.id)
            YM = YooMoney(checkout.service_id, checkout.service_key)
            YM.get_history(order_ids_list)

def check_invoices():
    try:
        invoices = Invoice.get_not_processed_invoices()
        if not invoices:
            return
        for invoice in invoices:
            if invoice.order_id is None or str(invoice.order_id) == '':
                continue

            logging.error(str(invoice.order_id))

            telegram_id = invoice.telegram_id
            order_id = invoice.order_id
            title = invoice.title
            checkout = Checkout.get_checkout_by_id(invoice.checkout_id)
            if invoice.source == "sjbody payment page": #доп запрос в тильду
                res = send_post_to_tilda(order_id, checkout.type)
                if res:
                    invoice = Invoice.update_invoice_field(invoice.id, 'invoice_processed', True)
                    send_message(api_token, spartak_chat_id, invoice.order_id)
                    logging.error(f"({order_id}) успешно отправлен пост запрос")
                else:
                    logging.error(f"({order_id}) пост запрос не был отправлен!!!")
                continue
            post = Post.get_post(invoice.checkout_id)
            if not post: #Не нашел - пропустил итарацию
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                logging.error(f"Invoice {invoice.id}: не найдена запись в таблице POST с полем checkout_id = {invoice.checkout_id}, {current_time}")
                continue

            conn = psycopg2.connect(
                host=post.host,
                port=post.port,
                database=post.database,
                user=post.user,
                password=post.password
            )

            cur = conn.cursor()
            # query = f"""UPDATE "user"
            # SET date_sub_end = CASE
            #     WHEN date_sub_end > CURRENT_TIMESTAMP THEN date_sub_end + INTERVAL '1 month'
            #     ELSE CURRENT_TIMESTAMP + INTERVAL '1 month'
            #     END
            # WHERE user_id = '{telegram_id}';"""
            query = f"""{post.SQL_query.format(telegram_id=telegram_id, order_id = order_id, title = title)}"""
            # print(query)
            cur.execute(query)
            affected_rows = cur.rowcount
            conn.commit()
            cur.close()
            conn.close()
            if affected_rows > 0:
                invoice = Invoice.update_invoice_field(invoice.id, 'invoice_processed', True)
            logging.error(f"({order_id}) Количество измененных строк: {affected_rows}")
        return True

    except Exception as e:
        logging.error(str(e))
        return str(e)


if __name__ == '__main__':
    scheduler.start()
    app.run(debug=True, host='0.0.0.0', port=3600, use_reloader = False)

