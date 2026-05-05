import React, { useState, useEffect } from "react";
import { useAuth } from "../services/AuthContext";
import { sampleMeetings } from "../data/sampleMeetings";
import Calendar from "./Calendar/Calendar";
import ChatBox from "./Chat/ChatBox";
import "../styles/PageCalendar.css";

const PageCalendar = () => {
  const { user } = useAuth();
  const [meetings, setMeetings] = useState([]);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [view, setView] = useState("month");
  const [isChatOpen, setIsChatOpen] = useState(false);

  useEffect(() => {
    fetchMeetings();
  }, []);

  const fetchMeetings = async () => {
    try {
      const response = await fetch("http://localhost:5000/api/meetings", {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("token")}`,
          "Content-Type": "application/json",
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setMeetings(data.meetings || data || []);
    } catch (error) {
      console.error("Failed to fetch meetings:", error);
      setMeetings(sampleMeetings);
    }
  };

  const toggleChat = () => {
    setIsChatOpen((prev) => !prev);
  };

  return (
    <div className="page-calendar">
      <Calendar
        meetings={meetings}
        selectedDate={selectedDate}
        setSelectedDate={setSelectedDate}
        view={view}
        setView={setView}
        onMeetingUpdate={fetchMeetings}
      />

      <div className={`chat-widget-panel ${isChatOpen ? "open" : ""}`}>
        {isChatOpen && (
          <ChatBox
            meetings={meetings}
            selectedDate={selectedDate}
            onMeetingsUpdate={fetchMeetings}
          />
        )}
      </div>

      <button
        className="chat-toggle-button"
        onClick={toggleChat}
        aria-label={isChatOpen ? "Close chat" : "Open chat"}
      >
        {isChatOpen ? "✕" : "💬"}
      </button>
    </div>
  );
};

export default PageCalendar;
