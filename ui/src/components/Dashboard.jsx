import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from '../services/AuthContext';
import Calendar from './Calendar/Calendar';
import ChatBox from './Chat/ChatBox';
import Sidebar from './Layout/Sidebar';
import Topbar from './Layout/Topbar';
import '../styles/dashboard.css';
import { sampleMeetings } from '../data/sampleMeetings'; // ✅ Keep this

const Dashboard = () => {
  const { user, logout } = useAuth();
  const [meetings, setMeetings] = useState([]);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [view, setView] = useState('month');

  // ✅ SINGLE useEffect - Use sample data for now
  useEffect(() => {
    fetchMeetings();
  }, []);

  const fetchMeetings = async () => {
    try {
      const response = await fetch('http://localhost:5000/api/meetings', {
        headers: { 
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json'
        }
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      console.log('Fetched meetings:', data);
      setMeetings(data.meetings || data);
    } catch (error) {
      console.error('Failed to fetch meetings:', error);
      // Fallback to sample data on API error
      setMeetings(sampleMeetings);
    }
  };

  return (
    <div className="dashboard">
      {/* <Sidebar user={user} logout={logout} /> */}
      <div className="main-content">
        <Topbar user={user} />
        <div className="dashboard-content">
          <div className="calendar-section">
            <Calendar
              meetings={meetings}
              selectedDate={selectedDate}
              setSelectedDate={setSelectedDate}
              view={view}
              setView={setView}
              onMeetingUpdate={fetchMeetings}
            />
          </div>
          <div className="chat-section">
            <ChatBox 
              meetings={meetings}
              onMeetingsUpdate={fetchMeetings}
              selectedDate={selectedDate}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;