import { ArrowUpRight, Heart, Instagram, Linkedin, MapPin, Phone } from 'lucide-react'
import { Link } from 'react-router-dom'
import Brand from './Brand.jsx'

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-main">
        <div className="footer-intro"><Brand light /><p>Making the connection between generous donors and the people who need them most.</p><div className="social-links"><a href="#instagram" aria-label="Instagram"><Instagram size={17} /></a><a href="#linkedin" aria-label="LinkedIn"><Linkedin size={17} /></a></div></div>
        <div><h4>Explore</h4><Link to="/about">About us</Link><Link to="/process">How it works</Link><Link to="/availability">Blood availability</Link><Link to="/become-a-donor">Become a donor</Link></div>
        <div><h4>For you</h4><Link to="/login">Donor portal</Link><Link to="/login">Hospital portal</Link><Link to="/register">Create an account</Link><Link to="/contact">Contact support</Link></div>
        <div className="footer-contact"><h4>Here to help</h4><p><MapPin size={16} /> 24/7 community support</p><p><Phone size={16} /> +1 (800) 555-LIFE</p><Link to="/contact" className="footer-contact-link">Get in touch <ArrowUpRight size={15} /></Link></div>
      </div>
      <div className="footer-bottom"><span>© 2025 GoodLink. Made with <Heart size={13} fill="currentColor" /> for every life.</span><span>Privacy · Terms · Accessibility</span></div>
    </footer>
  )
}
