import React, { useState, useEffect } from 'react';

export default function App() {
  const [terms, setTerms] = useState([]);
  const [selectedTerm, setSelectedTerm] = useState(null);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Sourcing parameters
  const [rate, setRate] = useState(158.0);
  const [weight, setWeight] = useState(250.0);
  const [limit, setLimit] = useState(5);
  
  // Filtering & searching terms
  const [searchTermsFilter, setSearchTermsFilter] = useState("");
  const [onlyShowDeals, setOnlyShowDeals] = useState(false);
  
  // Modals/forms
  const [showAddModal, setShowAddModal] = useState(false);
  const [newEnglishLabel, setNewEnglishLabel] = useState("");
  const [newJapaneseQuery, setNewJapaneseQuery] = useState("");
  
  // Load initial terms and exchange rate
  useEffect(() => {
    fetchTerms();
    fetchExchangeRate();
  }, []);
  
  const fetchTerms = async () => {
    try {
      const response = await fetch('/api/terms');
      if (response.ok) {
        const data = await response.json();
        setTerms(data);
      }
    } catch (err) {
      console.error("Failed to load terms:", err);
    }
  };
  
  const fetchExchangeRate = async () => {
    try {
      const response = await fetch('/api/rates');
      if (response.ok) {
        const data = await response.json();
        if (data.usd_jpy) {
          setRate(parseFloat(data.usd_jpy.toFixed(2)));
        }
      }
    } catch (err) {
      console.error("Failed to load exchange rate:", err);
    }
  };
  
  const handleSelectTerm = async (term) => {
    setSelectedTerm(term);
    setLoading(true);
    setError(null);
    setResults(null);
    
    try {
      const encodedQuery = encodeURIComponent(term.japanese_query);
      const url = `/api/search?query=${encodedQuery}&weight=${weight}&rate=${rate}&limit=${limit}`;
      const response = await fetch(url);
      
      if (!response.ok) {
        throw new Error(`Sourcing query returned code ${response.status}`);
      }
      
      const data = await response.json();
      setResults(data);
    } catch (err) {
      setError(err.message || "An unexpected error occurred during sourcing.");
    } finally {
      setLoading(false);
    }
  };
  
  const handleAddTerm = async (e) => {
    e.preventDefault();
    if (!newEnglishLabel || !newJapaneseQuery) return;
    
    try {
      const response = await fetch('/api/terms', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          english_label: newEnglishLabel,
          japanese_query: newJapaneseQuery,
          buyee_url: `https://buyee.jp/item/search/query/${encodeURIComponent(newJapaneseQuery)}`,
          params: {}
        })
      });
      
      if (response.ok) {
        fetchTerms();
        setShowAddModal(false);
        setNewEnglishLabel("");
        setNewJapaneseQuery("");
      }
    } catch (err) {
      console.error("Failed to add term:", err);
    }
  };
  
  const handleDeleteTerm = async (label, e) => {
    e.stopPropagation();
    if (!window.confirm(`Are you sure you want to delete "${label}"?`)) return;
    
    try {
      const response = await fetch(`/api/terms/${encodeURIComponent(label)}`, {
        method: 'DELETE'
      });
      
      if (response.ok) {
        fetchTerms();
        if (selectedTerm && selectedTerm.english_label.toLowerCase() === label.toLowerCase()) {
          setSelectedTerm(null);
          setResults(null);
        }
      }
    } catch (err) {
      console.error("Failed to delete term:", err);
    }
  };
  
  const filteredTerms = terms.filter(t => 
    t.english_label.toLowerCase().includes(searchTermsFilter.toLowerCase()) ||
    t.japanese_query.toLowerCase().includes(searchTermsFilter.toLowerCase())
  );
  
  const activeResults = results ? (
    onlyShowDeals 
      ? results.results.filter(r => ['STRONG BUY', 'BUY'].includes(r.deal_eval.action))
      : results.results
  ) : [];
  
  return (
    <div className="app-container">
      {/* Background decoration */}
      <div className="radial-bg"></div>
      
      {/* Top Navbar */}
      <header className="navbar">
        <div className="navbar-logo">
          <div className="logo-icon">🔀</div>
          <div>
            <h1>Arbitrage Finder</h1>
            <p>Japan Sourcing Engine</p>
          </div>
        </div>
        
        <div className="navbar-controls">
          <div className="control-item">
            <span className="control-label">USD/JPY:</span>
            <input 
              type="number" 
              value={rate} 
              onChange={(e) => setRate(parseFloat(e.target.value) || 158.0)}
              step="0.01"
              className="number-input rate-input" 
            />
          </div>
          <div className="control-item">
            <span className="control-label">Est. Weight (g):</span>
            <input 
              type="number" 
              value={weight} 
              onChange={(e) => setWeight(parseFloat(e.target.value) || 250.0)}
              className="number-input weight-input" 
            />
          </div>
          <div className="control-item">
            <span className="control-label">Max Items:</span>
            <input 
              type="number" 
              value={limit} 
              onChange={(e) => setLimit(parseInt(e.target.value) || 5)}
              className="number-input limit-input" 
            />
          </div>
          <button className="sync-btn" onClick={fetchExchangeRate} title="Refresh Exchange Rate">
            🔄
          </button>
        </div>
      </header>
      
      <main className="main-layout">
        {/* Sidebar */}
        <section className="sidebar-section">
          <div className="sidebar-header">
            <h3>Saved Watchlists</h3>
            <button className="add-btn" onClick={() => setShowAddModal(true)}>
              + Add Term
            </button>
          </div>
          
          <div className="search-box">
            <input 
              type="text" 
              placeholder="Search watchlist..." 
              value={searchTermsFilter}
              onChange={(e) => setSearchTermsFilter(e.target.value)}
              className="text-input search-input"
            />
          </div>
          
          <div className="terms-list">
            {filteredTerms.length > 0 ? (
              filteredTerms.map((term) => (
                <div 
                  key={term.english_label} 
                  className={`term-card ${selectedTerm?.english_label === term.english_label ? 'active' : ''}`}
                  onClick={() => handleSelectTerm(term)}
                >
                  <div className="term-info">
                    <span className="term-label">{term.english_label}</span>
                    <span className="term-query">{term.japanese_query}</span>
                  </div>
                  <button 
                    className="delete-term-btn" 
                    onClick={(e) => handleDeleteTerm(term.english_label, e)}
                    title="Remove term"
                  >
                    ×
                  </button>
                </div>
              ))
            ) : (
              <div className="empty-state-sidebar">No saved terms found.</div>
            )}
          </div>
        </section>
        
        {/* Content Feed */}
        <section className="feed-section">
          {selectedTerm ? (
            <div className="feed-container">
              {/* Query Meta Summary */}
              <div className="feed-header-meta">
                <div>
                  <h2>Sourcing: {selectedTerm.english_label}</h2>
                  <p className="query-meta-details">
                    Query: <span className="highlight-tag">{selectedTerm.japanese_query}</span> | 
                    eBay Avg Sold Price: <span className="price-tag">${results?.global_market_value_usd ? results.global_market_value_usd.toFixed(2) : '---'} USD</span>
                  </p>
                </div>
                
                <div className="filter-toggle">
                  <label className="toggle-label">
                    <input 
                      type="checkbox" 
                      checked={onlyShowDeals} 
                      onChange={(e) => setOnlyShowDeals(e.target.checked)} 
                    />
                    <span>Show BUY Deals Only</span>
                  </label>
                </div>
              </div>
              
              {/* Loader */}
              {loading && (
                <div className="loading-state">
                  <div className="spinner"></div>
                  <p>Requesting marketplaces... This might take 3-5 seconds</p>
                </div>
              )}
              
              {/* Error */}
              {error && (
                <div className="error-state">
                  <span className="error-icon">⚠️</span>
                  <div className="error-content">
                    <h4>Fetch Failed</h4>
                    <p>{error}</p>
                    <button className="retry-btn" onClick={() => handleSelectTerm(selectedTerm)}>Retry Sourcing</button>
                  </div>
                </div>
              )}
              
              {/* Grid Feed */}
              {!loading && !error && results && (
                <div className="results-grid">
                  {activeResults.length > 0 ? (
                    activeResults.map((deal) => {
                      const evalData = deal.deal_eval;
                      const costData = deal.cost_breakdown;
                      const profit = evalData.net_profit_usd;
                      const margin = evalData.profit_margin_pct;
                      const isBuy = ['STRONG BUY', 'BUY'].includes(evalData.action);
                      const isStrongBuy = evalData.action === 'STRONG BUY';
                      
                      return (
                        <div key={deal.item_id} className={`deal-card ${isStrongBuy ? 'strong-buy-border' : isBuy ? 'buy-border' : ''}`}>
                          {/* Top Card Section: Platform & Score */}
                          <div className="deal-card-header">
                            <span className={`platform-badge ${deal.platform.replace(/\s+/g, '-').toLowerCase()}`}>
                              {deal.platform}
                            </span>
                            <span className={`score-badge ${evalData.action.toLowerCase().replace(/\s+/g, '-')}`}>
                              {evalData.action} (Score: {evalData.deal_score})
                            </span>
                          </div>
                          
                          {/* Image & Main Info */}
                          <div className="deal-card-body">
                            <div className="deal-image-container">
                              {deal.image_url ? (
                                <img src={deal.image_url} alt={deal.title_cleaned} className="deal-img" />
                              ) : (
                                <div className="deal-img-placeholder">📸 No Image</div>
                              )}
                            </div>
                            
                            <div className="deal-meta">
                              <h4 className="deal-title-cleaned">{deal.title_cleaned}</h4>
                              <p className="deal-title-raw" title="Original Japanese Title">{deal.title_raw}</p>
                              
                              <div className="meta-row">
                                <span className="meta-key">Item ID:</span>
                                <span className="meta-val font-mono">{deal.item_id}</span>
                              </div>
                              <div className="meta-row">
                                <span className="meta-key">Condition:</span>
                                <span className="meta-val">{deal.condition}</span>
                              </div>
                            </div>
                          </div>
                          
                          {/* Cost Breakdown Details */}
                          <div className="deal-cost-table">
                            <div className="cost-row">
                              <span>Base Price (JPY):</span>
                              <span className="font-mono">¥{deal.price_jpy.toLocaleString()}</span>
                            </div>
                            <div className="cost-row">
                              <span>Landed Cost (USD):</span>
                              <span className="font-mono">${costData.total_landed_usd.toFixed(2)}</span>
                            </div>
                            <div className="cost-row highlight">
                              <span>Estimated Profit:</span>
                              <span className={`font-mono profit-amount ${profit > 0 ? 'positive' : 'negative'}`}>
                                ${profit.toFixed(2)} ({margin.toFixed(1)}%)
                              </span>
                            </div>
                          </div>
                          
                          {/* Bidding Stats / Extra Info */}
                          <div className="cost-breakdown-tooltip">
                            <span>Base: ${(deal.price_jpy / rate).toFixed(2)} | Proxy Fee: ${costData.proxy_commission_usd.toFixed(2)} | Domestic: ${costData.domestic_shipping_usd.toFixed(2)} | Intl: ${costData.intl_shipping_usd.toFixed(2)} | Customs: ${costData.customs_duty_usd.toFixed(2)}</span>
                          </div>
                          
                          {/* Actions */}
                          <div className="deal-card-actions">
                            <a 
                              href={deal.buyee_url} 
                              target="_blank" 
                              rel="noopener noreferrer" 
                              className="action-btn buyee-btn"
                            >
                              Buy on Buyee 🔗
                            </a>
                          </div>
                        </div>
                      );
                    })
                  ) : (
                    <div className="empty-state-feed">
                      <h3>No Matching Listings Found</h3>
                      <p>Try searching another watchlist item or modifying your filter conditions.</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          ) : (
            <div className="welcome-state">
              <div className="welcome-icon">🔍</div>
              <h2>Select a Sourcing Term</h2>
              <p>Choose an item from your watchlist in the sidebar to fetch live bids, land estimates, and arbitrage scores.</p>
            </div>
          )}
        </section>
      </main>
      
      {/* Add Term Modal */}
      {showAddModal && (
        <div className="modal-backdrop">
          <div className="modal-content glass">
            <h3>Add New Search Term</h3>
            <form onSubmit={handleAddTerm}>
              <div className="form-group">
                <label>English Label (Display Name)</label>
                <input 
                  type="text" 
                  placeholder="e.g. Hoopa Promo Card" 
                  value={newEnglishLabel}
                  onChange={(e) => setNewEnglishLabel(e.target.value)}
                  required
                  className="text-input"
                />
              </div>
              <div className="form-group">
                <label>Japanese Search Query (Exact search term)</label>
                <input 
                  type="text" 
                  placeholder="e.g. フーパ xy p" 
                  value={newJapaneseQuery}
                  onChange={(e) => setNewJapaneseQuery(e.target.value)}
                  required
                  className="text-input"
                />
              </div>
              <div className="modal-actions">
                <button type="button" className="modal-btn-cancel" onClick={() => setShowAddModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="modal-btn-submit">
                  Save Keyword
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
