import { useState, useEffect } from 'react'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

function App() {
  const [activeTab, setActiveTab] = useState('results')
  const [results, setResults] = useState([])
  const [races, setRaces] = useState([])
  const [drivers, setDrivers] = useState([])
  const [seasons, setSeasons] = useState([])
  const [selectedSeason, setSelectedSeason] = useState(2024)
  const [driverStandings, setDriverStandings] = useState([])
  const [constructorStandings, setConstructorStandings] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  // Filters and pagination
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)
  const [grandPrixFilter, setGrandPrixFilter] = useState('')
  const [driverFilter, setDriverFilter] = useState('')
  const [sortField, setSortField] = useState('race_date')
  const [sortOrder, setSortOrder] = useState('desc')

  // AI states
  const [aiQuery, setAiQuery] = useState('')
  const [aiResponse, setAiResponse] = useState(null)
  const [aiLoading, setAiLoading] = useState(false)

  // RAG states
  const [ragQuery, setRagQuery] = useState('')
  const [ragResponse, setRagResponse] = useState(null)
  const [ragLoading, setRagLoading] = useState(false)

  // Fetch races and drivers on mount
  useEffect(() => {
    fetchSeasons()
    fetchRaces()
    fetchDrivers()
  }, [])

  // Fetch standings when season changes
  useEffect(() => {
    if (selectedSeason && activeTab === 'leaderboard') {
      fetchStandings()
    }
  }, [selectedSeason, activeTab])

  // Fetch results when filters change
  useEffect(() => {
    if (activeTab === 'results') {
      fetchResults()
    }
  }, [page, grandPrixFilter, driverFilter, sortField, sortOrder, activeTab])

  const fetchRaces = async () => {
    try {
      const response = await fetch(`${API_BASE}/races`)
      const data = await response.json()
      setRaces(data)
    } catch (err) {
      console.error('Error fetching races:', err)
    }
  }

  const fetchSeasons = async () => {
    try {
      const response = await fetch(`${API_BASE}/seasons`)
      const data = await response.json()
      setSeasons(data)
      if (data.length > 0) {
        setSelectedSeason(data[0].year)
      }
    } catch (err) {
      console.error('Error fetching seasons:', err)
    }
  }

  const fetchStandings = async () => {
    try {
      const [driversRes, constructorsRes] = await Promise.all([
        fetch(`${API_BASE}/standings/drivers?season=${selectedSeason}`),
        fetch(`${API_BASE}/standings/constructors?season=${selectedSeason}`)
      ])
      
      const driversData = await driversRes.json()
      const constructorsData = await constructorsRes.json()
      
      setDriverStandings(driversData)
      setConstructorStandings(constructorsData)
    } catch (err) {
      console.error('Error fetching standings:', err)
    }
  }

  const fetchDrivers = async () => {
    try {
      const response = await fetch(`${API_BASE}/drivers`)
      const data = await response.json()
      setDrivers(data)
    } catch (err) {
      console.error('Error fetching drivers:', err)
    }
  }

  const fetchResults = async () => {
    setLoading(true)
    setError(null)

    try {
      const params = new URLSearchParams({
        page: page.toString(),
        limit: '10',
        sort: sortField,
        order: sortOrder
      })

      if (grandPrixFilter) {
        params.append('grand_prix', grandPrixFilter)
      }
      if (driverFilter) {
        params.append('driver_code', driverFilter)
      }

      const response = await fetch(`${API_BASE}/results?${params}`)
      if (!response.ok) throw new Error('Failed to fetch results')

      const data = await response.json()
      setResults(data.results)
      setTotalPages(data.total_pages)
      setTotal(data.total)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleSort = (field) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortOrder('desc')
    }
    setPage(1)
  }

  const handleAiAsk = async () => {
    if (!aiQuery.trim()) return

    setAiLoading(true)
    setAiResponse(null)

    try {
      const response = await fetch(
        `${API_BASE}/ai/ask?query=${encodeURIComponent(aiQuery)}`
      )
      if (!response.ok) throw new Error('AI request failed')

      const data = await response.json()
      setAiResponse(data)
    } catch (err) {
      setAiResponse({ answer: `Error: ${err.message}`, query: aiQuery })
    } finally {
      setAiLoading(false)
    }
  }

  const handleRagAsk = async () => {
    if (!ragQuery.trim()) return

    setRagLoading(true)
    setRagResponse(null)

    try {
      const response = await fetch(
        `${API_BASE}/rag/ask?query=${encodeURIComponent(ragQuery)}`
      )
      if (!response.ok) throw new Error('RAG request failed')

      const data = await response.json()
      setRagResponse(data)
    } catch (err) {
      setRagResponse({ answer: `Error: ${err.message}`, query: ragQuery })
    } finally {
      setRagLoading(false)
    }
  }

  const renderResults = () => {
    if (loading) return <div className="loading">Loading results...</div>
    if (error) return <div className="error">Error: {error}</div>
    if (results.length === 0) return <div className="loading">No results found</div>

    return (
      <>
        <div className="filters">
          <div className="filter-group">
            <label>Grand Prix</label>
            <select
              value={grandPrixFilter}
              onChange={(e) => {
                setGrandPrixFilter(e.target.value)
                setPage(1)
              }}
            >
              <option value="">All Races</option>
              {races.map((race) => (
                <option key={race.id} value={race.grand_prix}>
                  {race.grand_prix}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label>Driver</label>
            <select
              value={driverFilter}
              onChange={(e) => {
                setDriverFilter(e.target.value)
                setPage(1)
              }}
            >
              <option value="">All Drivers</option>
              {drivers.map((driver) => (
                <option key={driver.id} value={driver.driver_code}>
                  {driver.first_name} {driver.last_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <table>
          <thead>
            <tr>
              <th onClick={() => handleSort('position')}>
                Position {sortField === 'position' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th>Driver</th>
              <th>Team</th>
              <th onClick={() => handleSort('race_date')}>
                Race {sortField === 'race_date' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th>Date</th>
              <th onClick={() => handleSort('points')}>
                Points {sortField === 'points' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
            </tr>
          </thead>
          <tbody>
            {results.map((result) => (
              <tr key={result.id}>
                <td>
                  <span className="position">P{result.position}</span>
                  {result.fastest_lap && <span className="fastest-lap">⚡ Fastest</span>}
                </td>
                <td>
                  <strong>{result.driver_name}</strong> ({result.driver_code})
                </td>
                <td>{result.team_name}</td>
                <td>{result.grand_prix}</td>
                <td>{new Date(result.race_date).toLocaleDateString()}</td>
                <td><strong>{result.points}</strong></td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="pagination">
          <div className="pagination-info">
            Showing {results.length} of {total} results (Page {page} of {totalPages})
          </div>
          <div className="pagination-controls">
            <button onClick={() => setPage(page - 1)} disabled={page === 1}>
              ← Previous
            </button>
            <button onClick={() => setPage(page + 1)} disabled={page >= totalPages}>
              Next →
            </button>
          </div>
        </div>
      </>
    )
  }

  const renderChart = () => {
    // Aggregate points per driver
    const driverPoints = {}

    results.forEach((result) => {
      if (!driverPoints[result.driver_name]) {
        driverPoints[result.driver_name] = 0
      }
      driverPoints[result.driver_name] += result.points
    })

    const chartData = Object.entries(driverPoints)
      .map(([name, points]) => ({ name, points }))
      .sort((a, b) => b.points - a.points)
      .slice(0, 8)

    return (
      <div className="chart-container">
        <h2>Driver Points Distribution</h2>
        <ResponsiveContainer width="100%" height={400}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" angle={-45} textAnchor="end" height={100} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="points" stroke="#667eea" strokeWidth={3} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    )
  }

  const renderAiChat = () => (
    <div className="ai-container">
      <div className="ai-input-group">
        <label>Ask me anything about Formula 1</label>
        <div className="ai-input-wrapper">
          <input
            type="text"
            value={aiQuery}
            onChange={(e) => setAiQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleAiAsk()}
            placeholder="e.g., What makes a good F1 driver?"
            disabled={aiLoading}
          />
          <button className="ai-button" onClick={handleAiAsk} disabled={aiLoading}>
            {aiLoading ? 'Thinking...' : 'Ask AI'}
          </button>
        </div>
      </div>

      {aiResponse && (
        <div className="ai-response">
          <h3>Question: {aiResponse.query}</h3>
          <p>{aiResponse.answer}</p>
        </div>
      )}
    </div>
  )

  const renderRagChat = () => (
    <div className="ai-container">
      <div className="ai-input-group">
        <label>Ask questions about race results (RAG-powered)</label>
        <div className="ai-input-wrapper">
          <input
            type="text"
            value={ragQuery}
            onChange={(e) => setRagQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleRagAsk()}
            placeholder="e.g., Who won the Bahrain Grand Prix?"
            disabled={ragLoading}
          />
          <button className="ai-button" onClick={handleRagAsk} disabled={ragLoading}>
            {ragLoading ? 'Searching...' : 'Ask RAG'}
          </button>
        </div>
      </div>

      {ragResponse && (
        <div className="ai-response">
          <h3>Question: {ragResponse.query}</h3>
          <p>{ragResponse.answer}</p>

          {ragResponse.sources && ragResponse.sources.length > 0 && (
            <div className="ai-sources">
              <h4>Sources:</h4>
              <ul>
                {ragResponse.sources.map((source, idx) => (
                  <li key={idx}>{source}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )

  const renderLeaderboard = () => (
    <div className="leaderboard-container">
      <div className="season-selector">
        <label>Select Season:</label>
        <select 
          value={selectedSeason} 
          onChange={(e) => setSelectedSeason(parseInt(e.target.value))}
        >
          {seasons.map(season => (
            <option key={season.year} value={season.year}>
              {season.year} Season
            </option>
          ))}
        </select>
      </div>

      <div className="standings-grid">
        {/* Driver Standings */}
        <div className="standings-section">
          <h2>🏆 Driver Championship</h2>
          {driverStandings.length === 0 ? (
            <p className="loading">No standings data available for {selectedSeason}</p>
          ) : (
            <table className="standings-table">
              <thead>
                <tr>
                  <th>Pos</th>
                  <th>Driver</th>
                  <th>Team</th>
                  <th>Points</th>
                  <th>Wins</th>
                </tr>
              </thead>
              <tbody>
                {driverStandings.map((standing) => (
                  <tr key={standing.position} className={standing.position <= 3 ? 'podium' : ''}>
                    <td className="position-cell">
                      <span className="position-badge">{standing.position}</span>
                      {standing.position === 1 && <span className="trophy">🥇</span>}
                      {standing.position === 2 && <span className="trophy">🥈</span>}
                      {standing.position === 3 && <span className="trophy">🥉</span>}
                    </td>
                    <td>
                      <strong>{standing.driver_first_name} {standing.driver_last_name}</strong>
                      <br />
                      <small>{standing.driver_code}</small>
                    </td>
                    <td>{standing.team_name}</td>
                    <td className="points-cell"><strong>{standing.points}</strong></td>
                    <td>{standing.wins}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* Constructor Standings */}
        <div className="standings-section">
          <h2>🏁 Constructor Championship</h2>
          {constructorStandings.length === 0 ? (
            <p className="loading">No standings data available for {selectedSeason}</p>
          ) : (
            <table className="standings-table">
              <thead>
                <tr>
                  <th>Pos</th>
                  <th>Team</th>
                  <th>Points</th>
                  <th>Wins</th>
                </tr>
              </thead>
              <tbody>
                {constructorStandings.map((standing) => (
                  <tr key={standing.position} className={standing.position <= 3 ? 'podium' : ''}>
                    <td className="position-cell">
                      <span className="position-badge">{standing.position}</span>
                      {standing.position === 1 && <span className="trophy">🥇</span>}
                      {standing.position === 2 && <span className="trophy">🥈</span>}
                      {standing.position === 3 && <span className="trophy">🥉</span>}
                    </td>
                    <td><strong>{standing.team_name}</strong></td>
                    <td className="points-cell"><strong>{standing.points}</strong></td>
                    <td>{standing.wins}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )

  return (
    <div className="app">
      <div className="header">
        <h1>🏎️ RaceLine AI</h1>
        <p>LLM-Powered Formula 1 Analytics Platform</p>
      </div>

      <div className="tabs">
        <button
          className={`tab-button ${activeTab === 'results' ? 'active' : ''}`}
          onClick={() => setActiveTab('results')}
        >
          📊 Race Results
        </button>
        <button
          className={`tab-button ${activeTab === 'leaderboard' ? 'active' : ''}`}
          onClick={() => setActiveTab('leaderboard')}
        >
          🏆 Championship
        </button>
        <button
          className={`tab-button ${activeTab === 'chart' ? 'active' : ''}`}
          onClick={() => setActiveTab('chart')}
        >
          📈 Analytics
        </button>
        <button
          className={`tab-button ${activeTab === 'ai' ? 'active' : ''}`}
          onClick={() => setActiveTab('ai')}
        >
          🤖 AI Chat
        </button>
        <button
          className={`tab-button ${activeTab === 'rag' ? 'active' : ''}`}
          onClick={() => setActiveTab('rag')}
        >
          🔍 RAG Q&A
        </button>
      </div>

      <div className="content">
        {activeTab === 'results' && renderResults()}
        {activeTab === 'leaderboard' && renderLeaderboard()}
        {activeTab === 'chart' && renderChart()}
        {activeTab === 'ai' && renderAiChat()}
        {activeTab === 'rag' && renderRagChat()}
      </div>
    </div>
  )
}

export default App