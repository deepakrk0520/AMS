package com.shopsphere.identity.auth;

public record TokenResponse(String accessToken, String tokenType, long expiresIn, UserResponse user) {
}
