package com.shopsphere.identity.auth;

import java.time.Duration;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ConflictException;
import com.shopsphere.identity.session.Sessions;
import com.shopsphere.identity.token.TokenIssuer;
import com.shopsphere.identity.token.TokenProperties;
import com.shopsphere.identity.user.Role;
import com.shopsphere.identity.user.User;
import com.shopsphere.identity.user.UserRepository;

/** Registration, login and logout. */
@Service
public class AuthService {

    private static final Logger log = LoggerFactory.getLogger(AuthService.class);

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final AuthenticationManager authenticationManager;
    private final TokenIssuer tokens;
    private final Duration tokenLifetime;
    private final Sessions sessions;
    private final LoginAttempts loginAttempts;

    public AuthService(UserRepository userRepository, PasswordEncoder passwordEncoder,
            AuthenticationManager authenticationManager, TokenIssuer tokens, TokenProperties tokenProperties, Sessions sessions,
            LoginAttempts loginAttempts) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.authenticationManager = authenticationManager;
        this.tokens = tokens;
        this.tokenLifetime = tokenProperties.expiration();
        this.sessions = sessions;
        this.loginAttempts = loginAttempts;
    }

    /** Creates a CUSTOMER account. Public registration can never create an ADMIN. */
    public UserResponse register(RegisterRequest request) {
        String email = normalize(request.email());
        if (userRepository.existsByEmail(email)) {
            log.warn("Registration rejected: email already registered");
            throw new ConflictException("Email is already registered");
        }
        User user = new User(request.firstName().trim(), request.lastName().trim(), email,
                passwordEncoder.encode(request.password()), Role.CUSTOMER);
        try {
            User saved = userRepository.saveAndFlush(user);
            log.info("User registered: id={}, role={}", saved.getId(), saved.getRole());
            return UserResponse.from(saved);
        } catch (DataIntegrityViolationException ex) {
            // Lost a race with a concurrent registration for the same email.
            log.warn("Registration rejected: duplicate email (concurrent request)");
            throw new ConflictException("Email is already registered");
        }
    }

    public TokenResponse login(LoginRequest request) {
        String email = normalize(request.email());
        if (loginAttempts.isBlocked(email)) {
            log.warn("Login refused: too many failed attempts");
            throw new TooManyAttemptsException();
        }
        try {
            authenticationManager.authenticate(
                    UsernamePasswordAuthenticationToken.unauthenticated(email, request.password()));
        } catch (AuthenticationException ex) {
            // Same response for unknown user, bad password, and disabled account.
            // The email is deliberately not logged (PII); the request id links this to the access log.
            log.warn("Login failed: {}", ex.getClass().getSimpleName());
            loginAttempts.recordFailure(email);
            throw new InvalidCredentialsException();
        }
        loginAttempts.reset(email);
        User user = userRepository.findByEmail(email).orElseThrow(InvalidCredentialsException::new);
        log.info("Login succeeded: userId={}", user.getId());
        return new TokenResponse(tokens.issue(user), "Bearer", tokenLifetime.toSeconds(), UserResponse.from(user));
    }

    /** Ends all sessions of this user, on every device. */
    @Transactional
    public void logout(UUID userId) {
        sessions.end(find(userId));
    }

    public UserResponse currentUser(UUID userId) {
        return UserResponse.from(find(userId));
    }

    private User find(UUID userId) {
        return userRepository.findById(userId).orElseThrow(InvalidCredentialsException::new);
    }

    private static String normalize(String email) {
        return email.trim().toLowerCase();
    }
}
