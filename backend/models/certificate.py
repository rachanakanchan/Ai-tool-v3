"""
Certificate model for tracking user achievements.
"""
from datetime import datetime
from db import db
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship


class Certificate(db.Model):
    """
    Certificate model - tracks user certifications.
    
    Certificate levels:
    - Beginner: Awarded when user passes Beginner level
    - Intermediate: Awarded when user passes Intermediate2 level
    - Specialist: Awarded when user passes Specialist2 level
    """
    
    __tablename__ = "certificates"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    certificate_type = Column(String(50), nullable=False)  # 'Beginner', 'Intermediate', 'Specialist'
    awarded_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User", backref="certificates")
    
    # Unique constraint - one certificate type per user
    __table_args__ = (
        db.UniqueConstraint('user_id', 'certificate_type', name='unique_user_certificate'),
    )
    
    def __repr__(self):
        return f"<Certificate {self.certificate_type} for user {self.user_id}>"
    
    def to_dict(self):
        """Convert certificate to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "certificate_type": self.certificate_type,
            "awarded_at": self.awarded_at.isoformat() + 'Z' if self.awarded_at else None,
        }
    
    @classmethod
    def get_qualifying_level(cls, passed_level: str) -> str:
        """
        Get the certificate type that should be awarded for passing a level.
        Returns None if the level doesn't qualify for a certificate.
        """
        # Map levels to certificate types
        level_to_certificate = {
            "Beginner": "Beginner",
            "Intermediate2": "Intermediate",
            "Specialist2": "Specialist",
        }
        return level_to_certificate.get(passed_level)
    
    @classmethod
    def award_if_eligible(cls, user_id: int, passed_level: str) -> "Certificate":
        """
        Award a certificate if the user is eligible based on passed level.
        Returns the certificate if awarded, None otherwise.
        """
        cert_type = cls.get_qualifying_level(passed_level)
        if not cert_type:
            return None
        
        # Check if user already has this certificate
        existing = cls.query.filter_by(
            user_id=user_id,
            certificate_type=cert_type
        ).first()
        
        if existing:
            return None  # Already has this certificate
        
        # Award the certificate
        certificate = cls(
            user_id=user_id,
            certificate_type=cert_type
        )
        db.session.add(certificate)
        db.session.commit()
        
        return certificate
    
    @classmethod
    def get_user_certificates(cls, user_id: int) -> list:
        """Get all certificates for a user."""
        return cls.query.filter_by(user_id=user_id).order_by(cls.awarded_at).all()

