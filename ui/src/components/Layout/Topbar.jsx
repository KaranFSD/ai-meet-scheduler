import React from 'react';
import '../../styles/layout.css';

const Topbar = ({ user }) => {
  return (
    <div className="topbar">
      <div className="topbar-search">
        <div style={{ position: 'relative', width: '100%' }}>
          <i 
            className="search-icon" 
            style={{ 
              position: 'absolute', 
              left: '20px', 
              top: '50%', 
              transform: 'translateY(-50%)',
              color: '#605e5c',
              fontSize: '16px'
            }}
          >
            🔍
          </i>
          <input
            type="text"
            className="search-input"
            placeholder="Search meetings, people..."
          />
        </div>
      </div>
      
      <div className="topbar-actions">
        <button className="action-btn">
          <span>🔔</span>
          Notifications
        </button>
        <button className="action-btn">
          <span>✉️</span>
          Messages
        </button>
      </div>
      
      <div className="topbar-user">
        <div className="user-avatar">
          {user?.name?.charAt(0).toUpperCase() || 'U'}
        </div>
        <div className="user-info">
          <div className="user-name">{user?.name || 'User'}</div>
          <div className="user-email">{user?.email || 'user@example.com'}</div>
        </div>
      </div>
    </div>
  );
};

export default Topbar;