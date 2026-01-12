from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Table, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime

Base = declarative_base()

# Association table for company relationships
company_relationships = Table(
    'company_relationships',
    Base.metadata,
    Column('company_id', Integer, ForeignKey('companies.id'), primary_key=True),
    Column('related_company_id', Integer, ForeignKey('companies.id'), primary_key=True),
    Column('relationship_type', String),
    Column('strength', Float, default=1.0),
    Column('created_at', DateTime, default=datetime.utcnow)
)


class Company(Base):
    __tablename__ = 'companies'

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    normalized_name = Column(String, index=True)
    industry = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    contracts = relationship('Contract', back_populates='company')
    locations = relationship('CompanyLocation', back_populates='company')
    news_mentions = relationship('NewsMention', back_populates='company')
    related_companies = relationship(
        'Company',
        secondary=company_relationships,
        primaryjoin=id == company_relationships.c.company_id,
        secondaryjoin=id == company_relationships.c.related_company_id,
        backref='related_to'
    )


class Location(Base):
    __tablename__ = 'locations'

    id = Column(Integer, primary_key=True)
    city = Column(String, nullable=True)
    state = Column(String, nullable=True)
    country = Column(String, default='USA')
    raw_location = Column(String)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    geocoded_at = Column(DateTime, nullable=True)

    # Relationships
    company_locations = relationship('CompanyLocation', back_populates='location')
    contracts = relationship('Contract', back_populates='location')


class CompanyLocation(Base):
    __tablename__ = 'company_locations'

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'))
    location_id = Column(Integer, ForeignKey('locations.id'))
    location_type = Column(String)  # 'headquarters', 'office', 'contract_site'
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    company = relationship('Company', back_populates='locations')
    location = relationship('Location', back_populates='company_locations')


class Contract(Base):
    __tablename__ = 'contracts'

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'))
    location_id = Column(Integer, ForeignKey('locations.id'), nullable=True)
    contract_number = Column(String, unique=True, index=True)
    contract_value = Column(String, nullable=True)
    contract_value_numeric = Column(Float, nullable=True)
    raw_text = Column(Text)
    source_url = Column(String)
    scraped_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    company = relationship('Company', back_populates='contracts')
    location = relationship('Location', back_populates='contracts')


class NewsArticle(Base):
    __tablename__ = 'news_articles'

    id = Column(Integer, primary_key=True)
    title = Column(String)
    url = Column(String, unique=True, index=True)
    content = Column(Text)
    published_at = Column(DateTime)
    source = Column(String)
    scraped_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    mentions = relationship('NewsMention', back_populates='article')


class NewsMention(Base):
    __tablename__ = 'news_mentions'

    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('news_articles.id'))
    company_id = Column(Integer, ForeignKey('companies.id'))
    context = Column(Text)
    sentiment = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    article = relationship('NewsArticle', back_populates='mentions')
    company = relationship('Company', back_populates='news_mentions')


# Database initialization
def get_engine(db_path='sqlite:///data/company_network.db'):
    return create_engine(db_path, echo=False)


def init_db(db_path='sqlite:///data/company_network.db'):
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine


def get_session(engine=None):
    if engine is None:
        engine = get_engine()
    Session = sessionmaker(bind=engine)
    return Session()
