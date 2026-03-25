from sqlalchemy import create_engine, and_, not_, func,  Column, Integer, String, Boolean, BigInteger, DateTime, or_
from sqlalchemy.sql.expression import exists
from sqlalchemy.orm import declarative_base, sessionmaker, aliased
from sqlalchemy.orm.exc import NoResultFound
from sqlalchemy.event import listens_for
from datetime import datetime, timedelta
import logging
from Connection import DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME
from contextlib import contextmanager


# подключение к базе данных
DB_URL = f'postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

engine = create_engine(DB_URL, pool_size=100, max_overflow=25, pool_recycle=60, pool_pre_ping=True)

Session = sessionmaker(bind=engine)

# базовый класс для моделей
Base = declarative_base()


# session = Session()

@contextmanager
def session_scope():
    session = Session()
    try:
        yield session
        # session.commit()
    except:
        session.rollback()
        raise
    finally:
        session.close()


def create_db_tables():
    Base.metadata.create_all(engine)


class Checkout(Base):
    __tablename__ = 'checkout'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255))
    type = Column(String(255))
    checkout_key = Column(String, unique=True)
    service_key = Column(String(255))
    service_url = Column(String(255))
    service_id = Column(String(255))
    service_min_amount = Column(Integer, default=0)
    service_secret_key = Column(String(255))
    service_secret_key_2 = Column(String(255))
    owner = Column(String(255))
    

    @staticmethod
    def get_checkouts_by_type(type):
        with session_scope() as session:
            checkouts = session.query(Checkout).filter_by(type=type).all()
            return checkouts

    @staticmethod
    def get_checkouts_by_owner(owner):
        with session_scope() as session:
            checkouts = session.query(Checkout).filter_by(owner=owner).all()
            return checkouts

    @staticmethod
    def get_checkout_by_key(checkout_key):
        with session_scope() as session:
            checkout = session.query(Checkout).filter_by(checkout_key=checkout_key).first()
            return checkout if checkout else False

    @staticmethod
    def get_checkout_by_id(checkout_id):
        with session_scope() as session:
            checkout = session.query(Checkout).filter_by(id=checkout_id).first()
            return checkout if checkout else False

    def get_checkout_id_list(type):
        with session_scope() as session:
            checkouts_id = session.query(Checkout.id).filter_by(type=type).all()
        return checkouts_id

class Invoice(Base):
    __tablename__ = 'invoices'
    id = Column(Integer, primary_key=True, autoincrement=True)
    checkout_id = Column(Integer)
    telegram_id = Column(BigInteger)
    price = Column(Integer)
    order_id = Column(String(255))
    title = Column(String(255))
    status = Column(Boolean, default=False)
    date_create = Column(DateTime, default=func.now())
    invoice_processed = Column(Boolean, default=False)
    source = Column(String(255))
    extra_field = Column(String)
    

    @staticmethod
    def get_invoices_by_checkout_id(checkout_id = checkout_id):
        with session_scope() as session:
            one_month_ago = datetime.now() - timedelta(days=30)
            invoices_with_checkout = session.query(Invoice.order_id).filter(Invoice.date_create >= one_month_ago, Invoice.status != True).all()
        order_ids = [row[0] for row in invoices_with_checkout]
        return order_ids

    # @staticmethod
    # def get_records(**kwargs):
    #     with session_scope() as session:
    #         query = session.query(Invoice)
    #         for key, value in kwargs.items():
    #             if hasattr(Invoice, key):
    #                 query = query.filter(getattr(Invoice, key) == value)
    #         records = query.all()
    #         return records
    @staticmethod
    def create_invoice(checkout_id, telegram_id, price, title, order_id=None, source=None, extra_field=None):
        with session_scope() as session:
            invoice = Invoice(checkout_id=checkout_id, telegram_id=telegram_id, price=price, order_id=order_id, title=title, source=source, extra_field=extra_field)
            session.add(invoice)
            session.commit()
            session.refresh(invoice)
            return invoice

    @staticmethod
    def update_invoice_field(invoice_id, field_name, new_value):
        with session_scope() as session:
            invoice = session.query(Invoice).filter_by(id=invoice_id).first()
            if invoice:
                setattr(invoice, field_name, new_value)
                session.commit()
                session.refresh(invoice)
                return invoice
            else:
                return None

    @staticmethod
    def get_invoice(order_id):
        with session_scope() as session:
            if str(order_id) != '':
                invoice = session.query(Invoice).filter_by(order_id=order_id).first()
                if str(invoice.order_id) == '' or invoice.order_id is None:
                    invoice = False
            else:
                invoice = False
            return invoice

    @staticmethod
    def get_not_processed_invoices():
        with session_scope() as session:
            invoices = session.query(Invoice).filter(Invoice.status.is_(True),
                                                 or_(Invoice.invoice_processed.is_(False),
                                                     Invoice.invoice_processed.is_(None))).all()
            return invoices


class Post(Base):
    __tablename__ = 'post'
    id = Column(Integer, primary_key=True, autoincrement=True)
    checkout_id = Column(Integer)
    SQL_query = Column(String)
    host = Column(String(255))
    port = Column(String(255))
    database = Column(String(255))
    user = Column(String(255))
    password = Column(String(255))
    
    @staticmethod
    def get_post(checkout_id):
        with session_scope() as session:
            post = session.query(Post).filter_by(checkout_id=checkout_id).first()
            return post