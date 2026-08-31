import { Route, BrowserRouter, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { TeamProvider } from './context/TeamContext'
import { ContractDecisionsPage } from './pages/ContractDecisionsPage'
import { DashboardPage } from './pages/DashboardPage'
import { ForecastPage } from './pages/ForecastPage'
import { NeedsPage } from './pages/NeedsPage'
import { PlayerProfilePage } from './pages/PlayerProfilePage'
import { PositionAnalysisPage } from './pages/PositionAnalysisPage'
import { RosterPage } from './pages/RosterPage'
import { ScenarioComparisonPage } from './pages/ScenarioComparisonPage'
import { SimulatorPage } from './pages/SimulatorPage'

export default function App() {
  return (
    <TeamProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<DashboardPage />} />
            <Route path="roster" element={<RosterPage />} />
            <Route path="positions" element={<PositionAnalysisPage />} />
            <Route path="players/:playerId" element={<PlayerProfilePage />} />
            <Route path="forecast" element={<ForecastPage />} />
            <Route path="needs" element={<NeedsPage />} />
            <Route path="contracts" element={<ContractDecisionsPage />} />
            <Route path="simulator" element={<SimulatorPage />} />
            <Route path="scenarios" element={<ScenarioComparisonPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </TeamProvider>
  )
}
