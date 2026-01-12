from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from backend.services.data_processor import DataProcessor
from backend.models.database import get_session, Company, Contract, NewsArticle
import asyncio

app = FastAPI(title="Company Network Visualization API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend')
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")


# Pydantic models
class ContractIngestRequest(BaseModel):
    file_path: str


class NewsFeedRequest(BaseModel):
    feed_url: str


class CompanyNetworkRequest(BaseModel):
    company_name: Optional[str] = None
    depth: int = 1


# Global data processor
processor = DataProcessor()


@app.get("/")
async def root():
    """Serve the main frontend page."""
    index_path = os.path.join(frontend_path, 'index.html')
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Company Network Visualization API"}


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "company-network-api"}


@app.get("/api/companies")
async def get_companies():
    """Get all companies."""
    session = get_session()
    try:
        companies = session.query(Company).all()
        return [{
            "id": c.id,
            "name": c.name,
            "normalized_name": c.normalized_name,
            "contract_count": len(c.contracts),
            "location_count": len(c.locations),
            "news_mentions": len(c.news_mentions)
        } for c in companies]
    finally:
        session.close()


@app.get("/api/companies/{company_id}")
async def get_company(company_id: int):
    """Get detailed company information."""
    session = get_session()
    try:
        company = session.query(Company).filter_by(id=company_id).first()
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")

        return {
            "id": company.id,
            "name": company.name,
            "normalized_name": company.normalized_name,
            "contracts": [{
                "id": c.id,
                "contract_number": c.contract_number,
                "value": c.contract_value,
                "location": c.location.raw_location if c.location else None,
                "scraped_at": c.scraped_at.isoformat()
            } for c in company.contracts],
            "locations": [{
                "city": cl.location.city,
                "state": cl.location.state,
                "coordinates": [cl.location.latitude, cl.location.longitude]
                if cl.location.latitude else None
            } for cl in company.locations],
            "news_mentions": [{
                "title": m.article.title,
                "url": m.article.url,
                "published_at": m.article.published_at.isoformat()
            } for m in company.news_mentions[:10]]
        }
    finally:
        session.close()


@app.get("/api/geographic-data")
async def get_geographic_data():
    """Get all companies with geographic coordinates."""
    try:
        data = processor.get_geographic_data()
        return {"data": data, "count": len(data)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/network")
async def get_network(company_name: Optional[str] = None, depth: int = 1):
    """Get company network data."""
    try:
        if company_name:
            # Get specific company network
            network = processor.network_analyzer.get_company_network(company_name, depth)
        else:
            # Get full network
            network = processor.get_network_data()

        return network
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/statistics")
async def get_statistics():
    """Get network statistics."""
    session = get_session()
    try:
        company_count = session.query(Company).count()
        contract_count = session.query(Contract).count()
        news_count = session.query(NewsArticle).count()

        # Get companies with most contracts
        from sqlalchemy import func
        top_companies = session.query(
            Company.name,
            func.count(Contract.id).label('contract_count')
        ).join(Contract).group_by(Company.id).order_by(
            func.count(Contract.id).desc()
        ).limit(10).all()

        return {
            "companies": company_count,
            "contracts": contract_count,
            "news_articles": news_count,
            "top_companies": [
                {"name": name, "contract_count": count}
                for name, count in top_companies
            ]
        }
    finally:
        session.close()


@app.post("/api/ingest/contracts")
async def ingest_contracts(request: ContractIngestRequest, background_tasks: BackgroundTasks):
    """Ingest contract data from JSON file."""
    if not os.path.exists(request.file_path):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        background_tasks.add_task(processor.process_contract_data, request.file_path)
        return {"status": "processing", "message": "Contract data ingestion started"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/ingest/news")
async def ingest_news(background_tasks: BackgroundTasks):
    """Ingest news articles from configured RSS feeds."""
    try:
        background_tasks.add_task(processor.process_news_articles)
        return {"status": "processing", "message": "News ingestion started"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/feeds")
async def add_news_feed(request: NewsFeedRequest):
    """Add a new RSS feed to monitor."""
    try:
        processor.news_service.add_feed(request.feed_url)
        return {"status": "success", "message": f"Feed added: {request.feed_url}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/feeds")
async def get_news_feeds():
    """Get all configured RSS feeds."""
    return {"feeds": processor.news_service.feeds}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
