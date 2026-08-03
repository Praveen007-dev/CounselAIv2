import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import Layout from './layout/Layout'
import LoadingSkeleton from './components/LoadingSkeleton'

const Home = lazy(() => import('./pages/Home'))
const LegalConsultation = lazy(() => import('./pages/LegalConsultation'))
const UploadDocument = lazy(() => import('./pages/UploadDocument'))
const Chat = lazy(() => import('./pages/Chat'))
const CaseBrief = lazy(() => import('./pages/CaseBrief'))
const About = lazy(() => import('./pages/About'))

function App() {
  return (
    <Layout>
      <Suspense fallback={<LoadingSkeleton />}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/consult" element={<LegalConsultation />} />
          <Route path="/upload" element={<UploadDocument />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/brief" element={<CaseBrief />} />
          <Route path="/about" element={<About />} />
        </Routes>
      </Suspense>
    </Layout>
  )
}

export default App
