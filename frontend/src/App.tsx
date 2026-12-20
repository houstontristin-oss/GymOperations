import { useEffect, useState } from 'react'

type ConnectionStatus = 'connecting' | 'online' | 'offline'

function App() {
  const [status, setStatus] =
    useState<ConnectionStatus>('connecting')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function checkHealth() {
      try {
        const response = await fetch('/api/health', {
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error('Backend unavailable')
        }

        const data = await response.json()

        setStatus(
          data.status === 'healthy' ? 'online' : 'offline'
        )
      } catch {
        if (!controller.signal.aborted) {
          setStatus('offline')
        }
      }
    }

    void checkHealth()

    return () => controller.abort()
  }, [attempt])

  return (
    <main className="dashboard">
      <header>
        <h1>GymOperations</h1>
        <p>Fitness facility operations and integration platform</p>
      </header>

      <section className="panel">
        <h2>System Health</h2>

        <div className={`status ${status}`} role="status">
          <span className="indicator" />
          {status === 'online'
            ? 'Backend connected'
            : status === 'connecting'
              ? 'Connecting to backend...'
              : 'Backend unavailable'}
        </div>

        <button
          onClick={() => {
            setStatus('connecting')
            setAttempt((value) => value + 1)
          }}
        >
          Refresh connection
        </button>
      </section>

      <footer>
        Development environment · Synthetic data only
      </footer>
    </main>
  )
}

export default App
