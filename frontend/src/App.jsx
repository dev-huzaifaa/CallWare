import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import CallDetail from './pages/CallDetail'
import Calls from './pages/Calls'
import Agents from './pages/Agents'
import AskAi from './pages/AskAI'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/call/:id" element={<CallDetail />} />
        <Route path="/calls" element={<Calls />} />
        <Route path="/agents" element={<Agents />} />
        <Route path="/ask" element={<AskAi />} />
      </Routes>
    </BrowserRouter>
  )
}
export default App