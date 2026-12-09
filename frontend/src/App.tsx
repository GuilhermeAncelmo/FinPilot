import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { SessionGate } from './components/SessionGate';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { PurchaseSimulator } from './pages/PurchaseSimulator';
import { FuturePlanner } from './pages/FuturePlanner';
import { Goals } from './pages/Goals';
import { Insights } from './pages/Insights';
import { IncomesPage } from './pages/Incomes';
import { ExpensesPage } from './pages/Expenses';
import { TransactionProvider } from './contexts/TransactionContext';
import { GlobalTransactionModal } from './components/ui/GlobalTransactionModal';

function App() {
  return (
    <Router>
      <SessionGate>
        {(session, signOut) => (
          <TransactionProvider key={session.id}>
            <GlobalTransactionModal />
            <Layout username={session.username} onSignOut={signOut}>
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/rendas" element={<IncomesPage />} />
                <Route path="/gastos" element={<ExpensesPage />} />
                <Route path="/simulator" element={<PurchaseSimulator />} />
                <Route path="/planner" element={<FuturePlanner />} />
                <Route path="/goals" element={<Goals />} />
                <Route path="/insights" element={<Insights />} />
                <Route path="*" element={<p>Página indisponível.</p>} />
              </Routes>
            </Layout>
          </TransactionProvider>
        )}
      </SessionGate>
    </Router>
  );
}

export default App;
