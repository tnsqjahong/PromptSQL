import { useState } from 'react';
import { DealStagePieChart, RecentDealsTable, MonthlySalesChart, TopSalesReps } from './components';

// Navigation items
const navItems = [
  { id: 'overview', label: 'Overview', icon: '🏠', color: 'bg-blue-500' },
  { id: 'deals-stage', label: 'Deal Pipeline', icon: '🎯', color: 'bg-purple-500' },
  { id: 'recent-deals', label: 'Recent Activity', icon: '📋', color: 'bg-emerald-500' },
  { id: 'monthly-sales', label: 'Sales Trends', icon: '📊', color: 'bg-amber-500' },
  { id: 'top-reps', label: 'Top Performers', icon: '🏆', color: 'bg-rose-500' },
];

// Page components
const OverviewPage = ({ onNavigate }: { onNavigate: (page: string) => void }) => (
  <div className="p-6">
    <div className="mb-8">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Welcome to Sales Analytics</h1>
      <p className="text-gray-600">Choose a section from the sidebar to view detailed analytics</p>
    </div>
    
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      {navItems.slice(1).map((item) => (
        <button
          key={item.id}
          onClick={() => onNavigate(item.id)}
          className="bg-white p-6 rounded-xl shadow-lg hover:shadow-xl transition-all duration-300 hover:-translate-y-1 text-left border border-gray-100"
        >
          <div className={`w-12 h-12 ${item.color} rounded-lg flex items-center justify-center text-2xl text-white mb-4`}>
            {item.icon}
          </div>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">{item.label}</h3>
          <p className="text-gray-600 text-sm">Click to view detailed analytics</p>
        </button>
      ))}
    </div>
  </div>
);

const DealsStageePage = () => (
  <div style={{ padding: '24px' }}>
    <div style={{ marginBottom: '24px' }}>
      <h1 style={{ fontSize: '24px', fontWeight: 'bold', color: '#111827', margin: '0 0 8px 0' }}>Deal Pipeline</h1>
      <p style={{ color: '#6b7280', margin: 0 }}>Track deals through your sales funnel</p>
    </div>
    <div style={{ 
      backgroundColor: 'white', 
      borderRadius: '12px', 
      boxShadow: '0 10px 25px rgba(0,0,0,0.1)', 
      padding: '24px' 
    }}>
      <div style={{ height: '400px' }}>
        <DealStagePieChart />
      </div>
    </div>
  </div>
);

const RecentDealsPage = () => (
  <div style={{ padding: '24px' }}>
    <div style={{ marginBottom: '24px' }}>
      <h1 style={{ fontSize: '24px', fontWeight: 'bold', color: '#111827', margin: '0 0 8px 0' }}>Recent Activity</h1>
      <p style={{ color: '#6b7280', margin: 0 }}>Latest deal movements and updates</p>
    </div>
    <div style={{ 
      backgroundColor: 'white', 
      borderRadius: '12px', 
      boxShadow: '0 10px 25px rgba(0,0,0,0.1)', 
      padding: '24px' 
    }}>
      <div style={{ height: '500px', overflow: 'auto' }}>
        <RecentDealsTable />
      </div>
    </div>
  </div>
);

const MonthlySalesPage = () => (
  <div style={{ padding: '24px' }}>
    <div style={{ marginBottom: '24px' }}>
      <h1 style={{ fontSize: '24px', fontWeight: 'bold', color: '#111827', margin: '0 0 8px 0' }}>Sales Trends</h1>
      <p style={{ color: '#6b7280', margin: 0 }}>Monthly performance and growth patterns</p>
    </div>
    <div style={{ 
      backgroundColor: 'white', 
      borderRadius: '12px', 
      boxShadow: '0 10px 25px rgba(0,0,0,0.1)', 
      padding: '24px' 
    }}>
      <div style={{ height: '400px' }}>
        <MonthlySalesChart />
      </div>
    </div>
  </div>
);

const TopRepsPage = () => (
  <div style={{ padding: '24px' }}>
    <div style={{ marginBottom: '24px' }}>
      <h1 style={{ fontSize: '24px', fontWeight: 'bold', color: '#111827', margin: '0 0 8px 0' }}>Top Performers</h1>
      <p style={{ color: '#6b7280', margin: 0 }}>Celebrate your sales champions</p>
    </div>
    <div style={{ 
      backgroundColor: 'white', 
      borderRadius: '12px', 
      boxShadow: '0 10px 25px rgba(0,0,0,0.1)', 
      padding: '24px' 
    }}>
      <div style={{ height: '500px', overflow: 'auto' }}>
        <TopSalesReps />
      </div>
    </div>
  </div>
);

// --- Main App Component ---
function App() {
  const [currentPage, setCurrentPage] = useState('overview');

  const renderPage = () => {
    switch (currentPage) {
      case 'overview':
        return <OverviewPage onNavigate={setCurrentPage} />;
      case 'deals-stage':
        return <DealsStageePage />;
      case 'recent-deals':
        return <RecentDealsPage />;
      case 'monthly-sales':
        return <MonthlySalesPage />;
      case 'top-reps':
        return <TopRepsPage />;
      default:
        return <OverviewPage onNavigate={setCurrentPage} />;
    }
  };

  return (
    <div style={{ 
      display: 'flex', 
      height: '100vh', 
      width: '100vw',
      backgroundColor: '#f3f4f6'
    }}>
      {/* Left Sidebar */}
      <div style={{
        width: '256px',
        backgroundColor: 'white',
        boxShadow: '0 10px 25px rgba(0,0,0,0.1)',
        borderRight: '1px solid #e5e7eb',
        display: 'flex',
        flexDirection: 'column'
      }}>
        {/* Logo */}
        <div style={{
          padding: '24px',
          borderBottom: '1px solid #e5e7eb',
          background: 'linear-gradient(to right, #dbeafe, #f3e8ff)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{
              width: '48px',
              height: '48px',
              background: 'linear-gradient(to right, #3b82f6, #8b5cf6)',
              borderRadius: '12px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 4px 6px rgba(0,0,0,0.1)'
            }}>
              <span style={{ color: 'white', fontSize: '20px', fontWeight: 'bold' }}>📊</span>
            </div>
            <div>
              <h1 style={{ fontSize: '20px', fontWeight: 'bold', color: '#111827', margin: 0 }}>
                Sales Analytics
              </h1>
              <p style={{ fontSize: '14px', color: '#6b7280', margin: 0 }}>Dashboard</p>
            </div>
          </div>
        </div>
        
        {/* Navigation */}
        <nav style={{ flex: 1, padding: '24px' }}>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {navItems.map((item) => (
              <li key={item.id} style={{ marginBottom: '12px' }}>
                <button
                  onClick={() => setCurrentPage(item.id)}
                  style={{
                    width: '100%',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '16px',
                    padding: '16px',
                    borderRadius: '12px',
                    border: 'none',
                    textAlign: 'left',
                    cursor: 'pointer',
                    transition: 'all 0.3s',
                    background: currentPage === item.id 
                      ? 'linear-gradient(to right, #3b82f6, #8b5cf6)' 
                      : 'transparent',
                    color: currentPage === item.id ? 'white' : '#374151',
                    boxShadow: currentPage === item.id 
                      ? '0 10px 25px rgba(0,0,0,0.15)' 
                      : 'none',
                    transform: currentPage === item.id ? 'scale(1.05)' : 'scale(1)'
                  }}
                  onMouseEnter={(e) => {
                    if (currentPage !== item.id) {
                      e.currentTarget.style.backgroundColor = '#f3f4f6';
                      e.currentTarget.style.boxShadow = '0 4px 6px rgba(0,0,0,0.1)';
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (currentPage !== item.id) {
                      e.currentTarget.style.backgroundColor = 'transparent';
                      e.currentTarget.style.boxShadow = 'none';
                    }
                  }}
                >
                  <span style={{ fontSize: '24px' }}>{item.icon}</span>
                  <span style={{ fontSize: '18px', fontWeight: '600' }}>{item.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </nav>
      </div>

      {/* Main Content */}
      <div style={{
        flex: 1,
        overflow: 'auto',
        backgroundColor: '#f9fafb'
      }}>
        {renderPage()}
      </div>
    </div>
  );
}

export default App;
