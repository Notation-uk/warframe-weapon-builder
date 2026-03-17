import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Header from './components/layout/Header';
import BuilderPage from './pages/BuilderPage';
import ModReviewPage from './pages/ModReviewPage';
import OptimiserPage from './pages/OptimiserPage';
import WeaponIndexPage from './pages/WeaponIndexPage';

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0a0e14] text-[#e0e6ed]">
        <Header />
        <main className="pt-16">
          <Routes>
            <Route path="/" element={<WeaponIndexPage />} />
            <Route path="/builder" element={<BuilderPage />} />
            <Route path="/builder/:weaponId" element={<BuilderPage />} />
            <Route path="/optimiser" element={<OptimiserPage />} />
            <Route path="/optimiser/:weaponId" element={<OptimiserPage />} />
            <Route path="/mod-review" element={<ModReviewPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
