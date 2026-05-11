import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_URL = 'http://127.0.0.1:8001';

function App() {
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [user, setUser] = useState(null);
  const [cards, setCards] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('login');

  // Form states
  const [loginData, setLoginData] = useState({ username: '', password: '' });
  const [registerData, setRegisterData] = useState({ username: '', email: '', password: '', full_name: '' });
  const [cardData, setCardData] = useState({ card_number: '', card_holder: '', expiry_month: '', expiry_year: '', cvv: '', card_type: 'CREDIT' });
  const [paymentData, setPaymentData] = useState({ card_id: '', amount: '', description: '' });

  useEffect(() => {
    if (token) {
      fetchUserData();
    }
  }, [token]);

  const fetchUserData = async () => {
    setLoading(true);
    try {
      const config = { headers: { Authorization: `Bearer ${token}` } };
      const [userRes, cardsRes, transactionsRes] = await Promise.all([
        axios.get(`${API_URL}/users/me`, config),
        axios.get(`${API_URL}/cards/`, config),
        axios.get(`${API_URL}/transactions/`, config)
      ]);
      setUser(userRes.data.user);
      setCards(cardsRes.data.cards || []);
      setTransactions(transactionsRes.data.transactions || []);
    } catch (err) {
      console.error(err);
      if (err.response?.status === 401) logout();
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await axios.post(`${API_URL}/auth/login`, loginData);
      localStorage.setItem('token', res.data.access_token);
      setToken(res.data.access_token);
    } catch (err) {
      alert('Login failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await axios.post(`${API_URL}/users/register`, registerData);
      localStorage.setItem('token', res.data.access_token);
      setToken(res.data.access_token);
    } catch (err) {
      alert('Registration failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleAddCard = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await axios.post(`${API_URL}/cards/add/`, cardData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      await fetchUserData();
      alert('Card added successfully');
      setCardData({ card_number: '', card_holder: '', expiry_month: '', expiry_year: '', cvv: '', card_type: 'CREDIT' });
    } catch (err) {
      alert('Failed to add card: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handlePayment = async (e) => {
    e.preventDefault();
    if (!paymentData.card_id || !paymentData.amount) {
      alert('Please select card and enter amount');
      return;
    }
    setLoading(true);
    try {
      const res = await axios.post(`${API_URL}/payments/make/`, {
        card_id: parseInt(paymentData.card_id),
        amount: parseFloat(paymentData.amount),
        description: paymentData.description
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      alert(`Payment ${res.data.status}: ${res.data.message}`);
      await fetchUserData();
      setPaymentData({ card_id: '', amount: '', description: '' });
    } catch (err) {
      alert('Payment failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    setCards([]);
    setTransactions([]);
  };

  // Login/Register Screen
  if (!token) {
    return (
      <div style={{ minHeight: '100vh', background: '#f3f4f6', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '20px' }}>
        <div style={{ background: 'white', padding: '30px', borderRadius: '10px', boxShadow: '0 4px 6px rgba(0,0,0,0.1)', width: '100%', maxWidth: '400px' }}>
          <h1 style={{ textAlign: 'center', marginBottom: '20px' }}>💳 Payment System</h1>

          <div style={{ display: 'flex', gap: '10px', marginBottom: '20px' }}>
            <button onClick={() => setActiveTab('login')} style={{ flex: 1, padding: '10px', background: activeTab === 'login' ? '#3b82f6' : '#e5e7eb', color: activeTab === 'login' ? 'white' : '#374151', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>Login</button>
            <button onClick={() => setActiveTab('register')} style={{ flex: 1, padding: '10px', background: activeTab === 'register' ? '#3b82f6' : '#e5e7eb', color: activeTab === 'register' ? 'white' : '#374151', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>Register</button>
          </div>

          {activeTab === 'login' && (
            <form onSubmit={handleLogin}>
              <input type="text" placeholder="Username" value={loginData.username} onChange={(e) => setLoginData({...loginData, username: e.target.value})} required style={{ width: '100%', padding: '10px', marginBottom: '10px', border: '1px solid #ddd', borderRadius: '5px' }} />
              <input type="password" placeholder="Password" value={loginData.password} onChange={(e) => setLoginData({...loginData, password: e.target.value})} required style={{ width: '100%', padding: '10px', marginBottom: '20px', border: '1px solid #ddd', borderRadius: '5px' }} />
              <button type="submit" disabled={loading} style={{ width: '100%', padding: '10px', background: '#3b82f6', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>{loading ? 'Loading...' : 'Login'}</button>
            </form>
          )}

          {activeTab === 'register' && (
            <form onSubmit={handleRegister}>
              <input type="text" placeholder="Username" value={registerData.username} onChange={(e) => setRegisterData({...registerData, username: e.target.value})} required style={{ width: '100%', padding: '10px', marginBottom: '10px', border: '1px solid #ddd', borderRadius: '5px' }} />
              <input type="email" placeholder="Email" value={registerData.email} onChange={(e) => setRegisterData({...registerData, email: e.target.value})} required style={{ width: '100%', padding: '10px', marginBottom: '10px', border: '1px solid #ddd', borderRadius: '5px' }} />
              <input type="text" placeholder="Full Name" value={registerData.full_name} onChange={(e) => setRegisterData({...registerData, full_name: e.target.value})} required style={{ width: '100%', padding: '10px', marginBottom: '10px', border: '1px solid #ddd', borderRadius: '5px' }} />
              <input type="password" placeholder="Password" value={registerData.password} onChange={(e) => setRegisterData({...registerData, password: e.target.value})} required style={{ width: '100%', padding: '10px', marginBottom: '20px', border: '1px solid #ddd', borderRadius: '5px' }} />
              <button type="submit" disabled={loading} style={{ width: '100%', padding: '10px', background: '#10b981', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>{loading ? 'Loading...' : 'Register'}</button>
            </form>
          )}

          <div style={{ textAlign: 'center', marginTop: '20px', fontSize: '12px', color: '#6b7280' }}>
            <p>API: {API_URL}</p>
            <p>Test Card: 4111111111111111 | CVV: 123</p>
          </div>
        </div>
      </div>
    );
  }

  // Dashboard
  return (
    <div style={{ minHeight: '100vh', background: '#f3f4f6' }}>
      <nav style={{ background: 'white', padding: '15px 20px', boxShadow: '0 1px 3px rgba(0,0,0,0.1)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ margin: 0 }}>💳 Payment System</h1>
        <div>
          <span style={{ marginRight: '15px' }}>👋 {user?.full_name || user?.username}</span>
          <button onClick={logout} style={{ padding: '5px 15px', background: '#ef4444', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>Logout</button>
        </div>
      </nav>

      <div style={{ maxWidth: '900px', margin: '20px auto', padding: '0 20px' }}>
        {/* Stats */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '15px', marginBottom: '20px' }}>
          <div style={{ background: 'white', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
            <h3>Cards</h3>
            <p style={{ fontSize: '24px', fontWeight: 'bold' }}>{cards.length}</p>
          </div>
          <div style={{ background: 'white', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
            <h3>Transactions</h3>
            <p style={{ fontSize: '24px', fontWeight: 'bold' }}>{transactions.length}</p>
          </div>
          <div style={{ background: 'white', padding: '15px', borderRadius: '8px', textAlign: 'center' }}>
            <h3>Total Spent</h3>
            <p style={{ fontSize: '24px', fontWeight: 'bold' }}>${transactions.filter(t => t.status === 'SUCCESS').reduce((s, t) => s + t.amount, 0).toFixed(2)}</p>
          </div>
        </div>

        {/* Add Card */}
        <div style={{ background: 'white', padding: '20px', borderRadius: '8px', marginBottom: '20px' }}>
          <h2>➕ Add Card</h2>
          <form onSubmit={handleAddCard} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '10px' }}>
            <input type="text" placeholder="Card Number (16 digits)" value={cardData.card_number} onChange={(e) => setCardData({...cardData, card_number: e.target.value.replace(/\s/g, '')})} required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <input type="text" placeholder="Card Holder" value={cardData.card_holder} onChange={(e) => setCardData({...cardData, card_holder: e.target.value})} required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <input type="number" placeholder="Expiry Month (MM)" value={cardData.expiry_month} onChange={(e) => setCardData({...cardData, expiry_month: e.target.value})} required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <input type="number" placeholder="Expiry Year (YYYY)" value={cardData.expiry_year} onChange={(e) => setCardData({...cardData, expiry_year: e.target.value})} required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <input type="text" placeholder="CVV" value={cardData.cvv} onChange={(e) => setCardData({...cardData, cvv: e.target.value})} required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <button type="submit" disabled={loading} style={{ padding: '8px', background: '#3b82f6', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>Add Card</button>
          </form>
        </div>

        {/* Make Payment */}
        <div style={{ background: 'white', padding: '20px', borderRadius: '8px', marginBottom: '20px' }}>
          <h2>💰 Make Payment</h2>
          <form onSubmit={handlePayment} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '10px' }}>
            <select value={paymentData.card_id} onChange={(e) => setPaymentData({...paymentData, card_id: e.target.value})} required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }}>
              <option value="">Select Card</option>
              {cards.map(card => <option key={card.id} value={card.id}>{card.masked_number}</option>)}
            </select>
            <input type="number" placeholder="Amount" value={paymentData.amount} onChange={(e) => setPaymentData({...paymentData, amount: e.target.value})} step="0.01" required style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <input type="text" placeholder="Description" value={paymentData.description} onChange={(e) => setPaymentData({...paymentData, description: e.target.value})} style={{ padding: '8px', border: '1px solid #ddd', borderRadius: '5px' }} />
            <button type="submit" disabled={loading || cards.length === 0} style={{ padding: '8px', background: '#10b981', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>Pay Now</button>
          </form>
        </div>

        {/* Transactions */}
        <div style={{ background: 'white', padding: '20px', borderRadius: '8px' }}>
          <h2>📋 Recent Transactions</h2>
          {transactions.length === 0 ? (
            <p>No transactions yet</p>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #ddd' }}>
                  <th style={{ textAlign: 'left', padding: '10px' }}>Amount</th>
                  <th style={{ textAlign: 'left', padding: '10px' }}>Status</th>
                  <th style={{ textAlign: 'left', padding: '10px' }}>Description</th>
                  <th style={{ textAlign: 'left', padding: '10px' }}>Date</th>
                </tr>
              </thead>
              <tbody>
                {transactions.slice(0, 10).map(tx => (
                  <tr key={tx.id} style={{ borderBottom: '1px solid #ddd' }}>
                    <td style={{ padding: '10px' }}>${tx.amount.toFixed(2)}</td>
                    <td style={{ padding: '10px' }}>
                      <span style={{ padding: '2px 8px', borderRadius: '12px', fontSize: '12px', background: tx.status === 'SUCCESS' ? '#d1fae5' : '#fee2e2', color: tx.status === 'SUCCESS' ? '#065f46' : '#991b1b' }}>{tx.status}</span>
                    </td>
                    <td style={{ padding: '10px' }}>{tx.description || '-'}</td>
                    <td style={{ padding: '10px' }}>{new Date(tx.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;