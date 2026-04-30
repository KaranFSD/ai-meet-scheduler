import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import '../../styles/layout.css';

const Sidebar = ({ user, logout }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const navItems = [
    { icon: '📅', label: 'Calendar', path: '/dashboard' },
    { icon: '👥', label: 'Meetings', path: '/meetings' },
    { icon: '📊', label: 'Analytics', path: '/analytics' },
    { icon: '⚙️', label: 'Settings', path: '/settings' },
  ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="sidebar">
      <div className="sidebar-nav">
        <div className="logo">
          <span>📋</span>
          ScheduleAI
        </div>
        
        <nav>
          {navItems.map((item) => (
            <div
              key={item.path}
              className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
              onClick={() => navigate(item.path)}
            >
              <span>{item.icon}</span>
              {item.label}
            </div>
          ))}
        </nav>
      </div>
      
      <div className="logout-section">
        <button className="logout-btn" onClick={handleLogout}>
          <span>🚪</span>
          Logout
        </button>
      </div>
    </div>
  );
};

export default Sidebar;