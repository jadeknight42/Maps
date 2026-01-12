// Company Network Visualization Application

class CompanyNetworkApp {
    constructor() {
        this.map = null;
        this.markers = [];
        this.networkData = null;
        this.currentView = 'map';
        this.selectedCompany = null;

        this.init();
    }

    async init() {
        this.initMap();
        this.initEventListeners();
        await this.loadData();
    }

    initMap() {
        // Initialize Leaflet map
        this.map = L.map('map').setView([39.8283, -98.5795], 4); // Center of USA

        // Add tile layer
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors',
            maxZoom: 18
        }).addTo(this.map);
    }

    initEventListeners() {
        // Toggle view button
        document.getElementById('toggleView').addEventListener('click', () => {
            this.toggleView();
        });

        // Refresh data button
        document.getElementById('refreshData').addEventListener('click', () => {
            this.loadData();
        });

        // Ingest news button
        document.getElementById('ingestNews').addEventListener('click', () => {
            this.ingestNews();
        });

        // Search input
        document.getElementById('searchCompany').addEventListener('input', (e) => {
            this.searchCompany(e.target.value);
        });

        // Company filter
        document.getElementById('companyFilter').addEventListener('change', (e) => {
            this.filterByCompany(e.target.value);
        });

        // Close info panel
        document.getElementById('closeInfo').addEventListener('click', () => {
            document.getElementById('infoPanel').classList.remove('active');
        });
    }

    async loadData() {
        try {
            // Show loading
            this.showLoading();

            // Load geographic data
            const geoResponse = await fetch('/api/geographic-data');
            const geoData = await geoResponse.json();

            // Load network data
            const networkResponse = await fetch('/api/network');
            this.networkData = await networkResponse.json();

            // Load statistics
            const statsResponse = await fetch('/api/statistics');
            const stats = await statsResponse.json();

            // Update UI
            this.updateMap(geoData.data);
            this.updateStatistics(stats);
            this.populateCompanyFilter(geoData.data);

            this.hideLoading();
        } catch (error) {
            console.error('Error loading data:', error);
            alert('Failed to load data. Please try again.');
            this.hideLoading();
        }
    }

    updateMap(locations) {
        // Clear existing markers
        this.markers.forEach(marker => marker.remove());
        this.markers = [];

        // Create marker clusters by location
        const locationGroups = {};

        locations.forEach(loc => {
            const key = `${loc.latitude},${loc.longitude}`;
            if (!locationGroups[key]) {
                locationGroups[key] = [];
            }
            locationGroups[key].push(loc);
        });

        // Add markers for each location
        Object.entries(locationGroups).forEach(([key, companies]) => {
            const [lat, lng] = key.split(',').map(Number);

            // Create marker with size based on number of companies
            const markerSize = Math.min(10 + companies.length * 2, 30);

            const marker = L.circleMarker([lat, lng], {
                radius: markerSize,
                fillColor: this.getColorByActivity(companies),
                color: '#fff',
                weight: 2,
                opacity: 1,
                fillOpacity: 0.7
            }).addTo(this.map);

            // Create popup content
            const popupContent = this.createPopupContent(companies);
            marker.bindPopup(popupContent);

            // Add click handler
            marker.on('click', () => {
                if (companies.length === 1) {
                    this.showCompanyDetails(companies[0].company_id);
                }
            });

            this.markers.push(marker);
        });

        // Add connections between related companies
        if (this.networkData && this.networkData.edges) {
            this.drawConnections(locations);
        }
    }

    getColorByActivity(companies) {
        const totalContracts = companies.reduce((sum, c) => sum + c.contract_count, 0);

        if (totalContracts > 20) return '#e74c3c';
        if (totalContracts > 10) return '#f39c12';
        if (totalContracts > 5) return '#3498db';
        return '#2ecc71';
    }

    createPopupContent(companies) {
        const totalContracts = companies.reduce((sum, c) => sum + c.contract_count, 0);
        const totalNews = companies.reduce((sum, c) => sum + c.news_mentions, 0);

        let content = `
            <div class="popup-content">
                <h3>${companies[0].location}</h3>
                <p><strong>${companies.length}</strong> ${companies.length === 1 ? 'company' : 'companies'}</p>
                <p><strong>${totalContracts}</strong> contracts</p>
                <p><strong>${totalNews}</strong> news mentions</p>
        `;

        if (companies.length <= 3) {
            content += '<div style="margin-top: 10px;">';
            companies.forEach(company => {
                content += `
                    <div style="margin: 5px 0; padding: 5px; background: #f8f9fa; border-radius: 4px;">
                        <strong>${company.company}</strong><br>
                        <small>${company.contract_count} contracts</small>
                    </div>
                `;
            });
            content += '</div>';
        }

        if (companies.length === 1) {
            content += `<button class="popup-btn" onclick="app.showCompanyDetails(${companies[0].company_id})">View Details</button>`;
        }

        content += '</div>';
        return content;
    }

    drawConnections(locations) {
        // Create a map of company to location
        const companyLocations = {};
        locations.forEach(loc => {
            companyLocations[loc.company] = [loc.latitude, loc.longitude];
        });

        // Draw lines for relationships
        if (this.networkData && this.networkData.edges) {
            this.networkData.edges.forEach(edge => {
                const source = this.networkData.nodes.find(n => n.id === edge.source);
                const target = this.networkData.nodes.find(n => n.id === edge.target);

                if (source && target) {
                    const sourceLocations = source.locations;
                    const targetLocations = target.locations;

                    if (sourceLocations.length > 0 && targetLocations.length > 0) {
                        // Find coordinates for both companies
                        const sourceLoc = locations.find(l => l.company === source.name);
                        const targetLoc = locations.find(l => l.company === target.name);

                        if (sourceLoc && targetLoc) {
                            const line = L.polyline(
                                [[sourceLoc.latitude, sourceLoc.longitude],
                                 [targetLoc.latitude, targetLoc.longitude]],
                                {
                                    color: this.getRelationshipColor(edge.types),
                                    weight: Math.min(edge.strength, 3),
                                    opacity: 0.4,
                                    dashArray: edge.types.includes('mentioned_together') ? '5, 10' : null
                                }
                            ).addTo(this.map);

                            this.markers.push(line);
                        }
                    }
                }
            });
        }
    }

    getRelationshipColor(types) {
        if (types.includes('partnership')) return '#4caf50';
        if (types.includes('supplier')) return '#2196f3';
        if (types.includes('competitor')) return '#f44336';
        return '#999';
    }

    async showCompanyDetails(companyId) {
        try {
            const response = await fetch(`/api/companies/${companyId}`);
            const company = await response.json();

            const panel = document.getElementById('infoPanel');
            const title = document.getElementById('infoTitle');
            const content = document.getElementById('infoContent');

            title.textContent = company.name;

            let html = `
                <div class="info-section">
                    <h4>Overview</h4>
                    <p><strong>Normalized Name:</strong> ${company.normalized_name}</p>
                    <p><strong>Total Contracts:</strong> ${company.contracts.length}</p>
                    <p><strong>Locations:</strong> ${company.locations.length}</p>
                    <p><strong>News Mentions:</strong> ${company.news_mentions.length}</p>
                </div>
            `;

            if (company.locations.length > 0) {
                html += `
                    <div class="info-section">
                        <h4>Locations</h4>
                        <ul class="info-list">
                `;
                company.locations.forEach(loc => {
                    if (loc.city && loc.state) {
                        html += `<li>${loc.city}, ${loc.state}</li>`;
                    }
                });
                html += `</ul></div>`;
            }

            if (company.contracts.length > 0) {
                html += `
                    <div class="info-section">
                        <h4>Recent Contracts</h4>
                        <ul class="info-list">
                `;
                company.contracts.slice(0, 5).forEach(contract => {
                    html += `
                        <li>
                            <strong>${contract.contract_number || 'N/A'}</strong><br>
                            Value: ${contract.value || 'N/A'}<br>
                            Location: ${contract.location || 'N/A'}
                        </li>
                    `;
                });
                html += `</ul></div>`;
            }

            if (company.news_mentions.length > 0) {
                html += `
                    <div class="info-section">
                        <h4>News Mentions</h4>
                        <ul class="info-list">
                `;
                company.news_mentions.forEach(mention => {
                    html += `
                        <li>
                            <a href="${mention.url}" target="_blank">${mention.title}</a><br>
                            <small>${new Date(mention.published_at).toLocaleDateString()}</small>
                        </li>
                    `;
                });
                html += `</ul></div>`;
            }

            content.innerHTML = html;
            panel.classList.add('active');
        } catch (error) {
            console.error('Error loading company details:', error);
            alert('Failed to load company details.');
        }
    }

    updateStatistics(stats) {
        document.getElementById('companyCount').textContent = stats.companies;
        document.getElementById('contractCount').textContent = stats.contracts;
        document.getElementById('newsCount').textContent = stats.news_articles;
        document.getElementById('locationCount').textContent = stats.companies;
    }

    populateCompanyFilter(locations) {
        const select = document.getElementById('companyFilter');
        const companies = [...new Set(locations.map(l => l.company))].sort();

        select.innerHTML = '<option value="">All Companies</option>';
        companies.forEach(company => {
            const option = document.createElement('option');
            option.value = company;
            option.textContent = company;
            select.appendChild(option);
        });
    }

    toggleView() {
        const mapView = document.getElementById('mapView');
        const networkView = document.getElementById('networkView');
        const toggleBtn = document.getElementById('toggleView');

        if (this.currentView === 'map') {
            mapView.classList.remove('active');
            networkView.classList.add('active');
            toggleBtn.textContent = 'Switch to Map View';
            this.currentView = 'network';
            this.renderNetworkGraph();
        } else {
            networkView.classList.remove('active');
            mapView.classList.add('active');
            toggleBtn.textContent = 'Switch to Network View';
            this.currentView = 'map';
        }
    }

    renderNetworkGraph() {
        if (!this.networkData) return;

        const svg = d3.select('#networkGraph');
        svg.selectAll('*').remove();

        const width = svg.node().getBoundingClientRect().width;
        const height = svg.node().getBoundingClientRect().height;

        const simulation = d3.forceSimulation(this.networkData.nodes)
            .force('link', d3.forceLink(this.networkData.edges)
                .id(d => d.id)
                .distance(100))
            .force('charge', d3.forceManyBody().strength(-300))
            .force('center', d3.forceCenter(width / 2, height / 2));

        const link = svg.append('g')
            .selectAll('line')
            .data(this.networkData.edges)
            .enter().append('line')
            .attr('class', d => 'link ' + (d.types[0] || ''))
            .attr('stroke-width', d => Math.sqrt(d.strength));

        const node = svg.append('g')
            .selectAll('g')
            .data(this.networkData.nodes)
            .enter().append('g')
            .attr('class', 'node')
            .call(d3.drag()
                .on('start', dragstarted)
                .on('drag', dragged)
                .on('end', dragended));

        node.append('circle')
            .attr('r', d => 5 + Math.sqrt(d.contract_count) * 2)
            .attr('fill', d => {
                if (d.contract_count > 20) return '#e74c3c';
                if (d.contract_count > 10) return '#f39c12';
                if (d.contract_count > 5) return '#3498db';
                return '#2ecc71';
            });

        node.append('text')
            .attr('dx', 12)
            .attr('dy', '.35em')
            .text(d => d.name);

        node.append('title')
            .text(d => `${d.name}\nContracts: ${d.contract_count}\nNews: ${d.news_count}`);

        simulation.on('tick', () => {
            link
                .attr('x1', d => d.source.x)
                .attr('y1', d => d.source.y)
                .attr('x2', d => d.target.x)
                .attr('y2', d => d.target.y);

            node
                .attr('transform', d => `translate(${d.x},${d.y})`);
        });

        function dragstarted(event, d) {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }

        function dragged(event, d) {
            d.fx = event.x;
            d.fy = event.y;
        }

        function dragended(event, d) {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
        }
    }

    searchCompany(query) {
        if (!query) {
            this.markers.forEach(m => m.setStyle ? m.setStyle({opacity: 1, fillOpacity: 0.7}) : null);
            return;
        }

        const lowerQuery = query.toLowerCase();
        this.markers.forEach(marker => {
            if (marker.setStyle) {
                const popup = marker.getPopup();
                if (popup) {
                    const content = popup.getContent();
                    const matches = content.toLowerCase().includes(lowerQuery);
                    marker.setStyle({
                        opacity: matches ? 1 : 0.2,
                        fillOpacity: matches ? 0.7 : 0.2
                    });
                }
            }
        });
    }

    filterByCompany(companyName) {
        if (!companyName) {
            this.markers.forEach(m => m.setStyle ? m.setStyle({opacity: 1, fillOpacity: 0.7}) : null);
            return;
        }

        this.markers.forEach(marker => {
            if (marker.setStyle) {
                const popup = marker.getPopup();
                if (popup) {
                    const content = popup.getContent();
                    const matches = content.includes(companyName);
                    marker.setStyle({
                        opacity: matches ? 1 : 0.2,
                        fillOpacity: matches ? 0.7 : 0.2
                    });

                    if (matches) {
                        this.map.setView(marker.getLatLng(), 8);
                    }
                }
            }
        });
    }

    async ingestNews() {
        try {
            const response = await fetch('/api/ingest/news', {
                method: 'POST'
            });
            const result = await response.json();
            alert(result.message);

            // Reload data after a delay
            setTimeout(() => this.loadData(), 5000);
        } catch (error) {
            console.error('Error ingesting news:', error);
            alert('Failed to ingest news. Please try again.');
        }
    }

    showLoading() {
        const mapView = document.getElementById('mapView');
        if (!document.querySelector('.loading')) {
            const loading = document.createElement('div');
            loading.className = 'loading';
            loading.innerHTML = '<div class="spinner"></div><p>Loading data...</p>';
            mapView.appendChild(loading);
        }
    }

    hideLoading() {
        const loading = document.querySelector('.loading');
        if (loading) {
            loading.remove();
        }
    }
}

// Initialize app
let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new CompanyNetworkApp();
});
