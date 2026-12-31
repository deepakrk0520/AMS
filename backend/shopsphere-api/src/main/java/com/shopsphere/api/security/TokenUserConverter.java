package com.shopsphere.api.security;

import java.util.List;

import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.InvalidBearerTokenException;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;

import com.shopsphere.api.user.User;
import com.shopsphere.api.user.UserRepository;

/**
 * Reads the user of a valid token from the database. So a logout, a blocked account or a changed role
 * counts at once, not only when the token expires. The price is one small query per request.
 */
class TokenUserConverter implements Converter<Jwt, AbstractAuthenticationToken> {

    private final UserRepository users;

    TokenUserConverter(UserRepository users) {
        this.users = users;
    }

    @Override
    public AbstractAuthenticationToken convert(Jwt token) {
        Number version = token.getClaim(JwtService.VERSION_CLAIM);
        User user = users.findByEmail(token.getSubject())
                .filter(User::isEnabled)
                .filter(found -> version != null && found.getTokenVersion() == version.intValue())
                .orElseThrow(() -> new InvalidBearerTokenException("The session has ended"));
        return new JwtAuthenticationToken(token,
                List.of(new SimpleGrantedAuthority("ROLE_" + user.getRole().name())));
    }
}
