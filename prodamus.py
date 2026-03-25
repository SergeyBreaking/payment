import logging
import hmac, hashlib
import json

class Prodamus:
    def create_invoice(service_key: str, service_url: str, invoice_id: int, price: int, customer_phone: str, customer_email: str, title: str):
        try:
            title=title.replace(" ", "_")

            params = {
                'order_id': str(invoice_id),
                'customer_phone': customer_phone,
                'customer_email': customer_email,
                'do': 'pay',
                'sys': f'{title}'
            }
            products = list()
            products.append({
                'name': title,
                'price': price,
                'quantity': 1
            })
            params.update({'products': products})

            try:
                logging.info("Prodamus logs (params): %s", params)
                user_encode_data = json.dumps(params, ensure_ascii=False).replace('"', "'")
                logging.info("Prodamus logs (user_encode_data): %s", user_encode_data)
                password = hmac.new(bytes(service_key, 'utf-8'), user_encode_data.encode(), hashlib.sha256).hexdigest()
                # password = jwt.encode(payload=params, key=k_key, algorithm="HS256")
            except Exception as e:
                password = ''
            logging.info(f"password: {password}")

            params.update({'signature': str(password)})

            url = str(service_url) + '?'
            url += 'order_id=' + params.get('order_id')
            url += '&customer_phone=' + params.get('customer_phone')
            url += '&customer_email=' + params.get('customer_email')
            url += '&do=' + params.get('do')
            url += '&sys=' + params.get('sys')

            # ii = 0
            # for product in params.get('products'):
            #     url += '&products[' + str(ii) + '][price]=' + str(product.get('price'))
            #     url += '&products[' + str(ii) + '][quantity]=' + str(product.get('quantity'))
            #     url += '&products[' + str(ii) + '][name]=' + str(product.get('name'))

            #     ii += 1
            for ii, product in enumerate(params.get('products')):
                url += f'&products[{ii}][price]={product.get("price")}'
                url += f'&products[{ii}][quantity]={product.get("quantity")}'
                url += f'&products[{ii}][name]={product.get("name")}'

            return {'status': 'success', 'pay_url': url, 'invoice_id': invoice_id}
        except Exception as e:
            logging.error(str(e))
            return {'status': 'error', 'text': e}