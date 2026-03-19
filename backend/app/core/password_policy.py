import re
from typing import Optional
from fastapi import HTTPException, status


class PasswordPolicyValidator:
    """
    Password policy validator for ensuring strong passwords.
    
    Policy:
    - Minimum 8 characters
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 digit
    - At least 1 special character (!@#$%^&*()_+-=[]{}|;:,.<>?)
    """
    
    MIN_LENGTH = 8
    MAX_LENGTH = 128
    
    def __init__(
        self,
        min_length: int = 8,
        require_uppercase: bool = True,
        require_lowercase: bool = True,
        require_digit: bool = True,
        require_special: bool = True
    ):
        self.min_length = min_length
        self.require_uppercase = require_uppercase
        self.require_lowercase = require_lowercase
        self.require_digit = require_digit
        self.require_special = require_special
    
    def validate(self, password: str) -> tuple[bool, Optional[str]]:
        """
        Validate password against policy.
        Returns (is_valid, error_message)
        """
        if not password:
            return False, "Password is required"
        
        if len(password) < self.min_length:
            return False, f"Password must be at least {self.min_length} characters long"
        
        if len(password) > self.MAX_LENGTH:
            return False, f"Password must not exceed {self.MAX_LENGTH} characters"
        
        if self.require_uppercase and not re.search(r'[A-Z]', password):
            return False, "Password must contain at least 1 uppercase letter"
        
        if self.require_lowercase and not re.search(r'[a-z]', password):
            return False, "Password must contain at least 1 lowercase letter"
        
        if self.require_digit and not re.search(r'\d', password):
            return False, "Password must contain at least 1 digit"
        
        if self.require_special and not re.search(r'[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', password):
            return False, "Password must contain at least 1 special character (!@#$%^&*()_+-=[]{}|;:,.<>?)"
        
        return True, None
    
    def validate_or_raise(self, password: str) -> None:
        """Validate password and raise HTTPException if invalid."""
        is_valid, error_message = self.validate(password)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_message
            )


password_validator = PasswordPolicyValidator()
