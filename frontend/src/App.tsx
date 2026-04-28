import { Routes, Route } from 'react-router-dom';

// Placeholder page components (to be implemented)
const Dashboard = () => <div className="p-8"><h1 className="text-3xl font-bold">Dashboard</h1><p className="mt-4">Welcome to Publish or Perish - Academic Discovery Platform</p></div>;
const Search = () => <div className="p-8"><h1 className="text-3xl font-bold">Search</h1><p className="mt-4">Multi-source academic search interface</p></div>;
const PicoBuilder = () => <div className="p-8"><h1 className="text-3xl font-bold">PICO Builder</h1><p className="mt-4">Cochrane-aligned PICO/PECO question builder</p></div>;
const TrendViz = () => <div className="p-8"><h1 className="text-3xl font-bold">Trend Visualization</h1><p className="mt-4">Publication trends and forecasting</p></div>;
const GapMatrix = () => <div className="p-8"><h1 className="text-3xl font-bold">Evidence Gap Matrix</h1><p className="mt-4">Visual gap analysis for systematic reviews</p></div>;
const Export = () => <div className="p-8"><h1 className="text-3xl font-bold">Export</h1><p className="mt-4">Export to PROSPERO, PRISMA, BibTeX, RIS</p></div>;

function App() {
  return (
    <div className="min-h-screen bg-background">
      {/* Navigation would go here */}
      <nav className="border-b bg-card">
        <div className="container mx-auto px-4 py-3 flex gap-6">
          <a href="/" className="font-semibold text-primary">Publish or Perish</a>
          <a href="/search" className="hover:text-primary">Search</a>
          <a href="/pico" className="hover:text-primary">PICO Builder</a>
          <a href="/trends" className="hover:text-primary">Trends</a>
          <a href="/gaps" className="hover:text-primary">Gap Matrix</a>
          <a href="/export" className="hover:text-primary">Export</a>
        </div>
      </nav>

      {/* Main content */}
      <main className="container mx-auto">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/search" element={<Search />} />
          <Route path="/pico" element={<PicoBuilder />} />
          <Route path="/trends" element={<TrendViz />} />
          <Route path="/gaps" element={<GapMatrix />} />
          <Route path="/export" element={<Export />} />
        </Routes>
      </main>

      {/* Footer */}
      <footer className="border-t mt-12 py-6 text-center text-muted-foreground">
        <p>Publish or Perish v1.0.0 - Cochrane-aligned Academic Discovery Platform</p>
      </footer>
    </div>
  );
}

export default App;