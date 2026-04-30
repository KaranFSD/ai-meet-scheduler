import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/homepage.css';

const HomePage = () => {
  const navigate = useNavigate();
  const [meetings, setMeetings] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    date: '',
    time: '',
    participants: ''
  });

  const handleAddMeeting = () => {
    // setShowModal(true);
        navigate('/dashboard');
  };

  const handleCloseMeeting = () => {
    setShowModal(false);
    setFormData({ title: '', date: '', time: '', participants: '' });
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const newMeeting = {
      id: Date.now(),
      title: formData.title,
      date: formData.date,
      time: formData.time,
      participants: formData.participants
    };
    setMeetings(prev => [...prev, newMeeting]);
    handleCloseMeeting();
  };

  const handleRescheduleMeeting = (meetingId) => {
    navigate(`/reschedule/${meetingId}`);
  };

  const handleDeleteMeeting = (meetingId) => {
    setMeetings(prev => prev.filter(meeting => meeting.id !== meetingId));
  };

  return (
    <div className="home-page">
      <header className="home-header">
        <h1>📅 SchedulerAI</h1>
        <p>Your intelligent meeting management assistant</p>
      </header>

      <section className="home-hero">
        <div className="hero-content">
          <h2>Manage Your Meetings Effortlessly</h2>
          <p>Schedule, reschedule, and organize all your meetings in one place with AI-powered assistance.</p>
          <button className="btn btn-primary" onClick={handleAddMeeting}>+ Schedule New Meeting</button>
        </div>
      </section>

      <section className="meetings-section">
        <div className="section-header">
          <h2>Upcoming Meetings</h2>
          <span className="meeting-count">{meetings.length}</span>
        </div>

        {meetings.length > 0 ? (
          <div className="meetings-grid">
            {meetings.map(meeting => (
              <div key={meeting.id} className="meeting-card">
                <div className="meeting-header">
                  <h3>{meeting.title}</h3>
                  <span className="meeting-badge">{meeting.date}</span>
                </div>
                <div className="meeting-details">
                  <p><span className="icon">🕐</span> {meeting.time}</p>
                  <p><span className="icon">👥</span> {meeting.participants} participants</p>
                </div>
                <div className="meeting-actions">
                  <button className="btn btn-secondary" onClick={() => handleRescheduleMeeting(meeting.id)}>Reschedule</button>
                  <button className="btn btn-danger" onClick={() => handleDeleteMeeting(meeting.id)}>Delete</button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <p>No meetings scheduled yet. Create your first meeting!</p>
          </div>
        )}
      </section>

      <section className="features-section">
        <h2>Features</h2>
        <div className="features-grid">
          <div className="feature-card">
            <span className="feature-icon">🤖</span>
            <h3>AI Assistant</h3>
            <p>Get intelligent suggestions for optimal meeting times</p>
          </div>
          <div className="feature-card">
            <span className="feature-icon">⏰</span>
            <h3>Smart Scheduling</h3>
            <p>Avoid conflicts and manage your calendar efficiently</p>
          </div>
          <div className="feature-card">
            <span className="feature-icon">📢</span>
            <h3>Notifications</h3>
            <p>Never miss an important meeting with timely reminders</p>
          </div>
          <div className="feature-card">
            <span className="feature-icon">👥</span>
            <h3>Collaboration</h3>
            <p>Easily invite and manage participants for your meetings</p>
          </div>
        </div>
      </section>

      {showModal && (
        <div className="modal-overlay" onClick={handleCloseMeeting}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h2>Schedule Meeting</h2>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>Meeting Title</label>
                <input type="text" name="title" placeholder="e.g., Team Meeting" value={formData.title} onChange={handleInputChange} required />
              </div>
              <div className="form-group">
                <label>Date</label>
                <input type="date" name="date" value={formData.date} onChange={handleInputChange} required />
              </div>
              <div className="form-group">
                <label>Time</label>
                <input type="time" name="time" value={formData.time} onChange={handleInputChange} required />
              </div>
              <div className="form-group">
                <label>Number of Participants</label>
                <input type="number" name="participants" placeholder="5" value={formData.participants} onChange={handleInputChange} min="1" />
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary">Schedule</button>
                <button type="button" className="btn btn-secondary" onClick={handleCloseMeeting}>Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default HomePage;
