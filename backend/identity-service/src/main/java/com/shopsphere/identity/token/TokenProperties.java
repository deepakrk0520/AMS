package com.shopsphere.identity.token;

import java.time.Duration;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

/**
 * Without the private key and the secret, the service refuses to start.
 *
 * @param privateKey RSA key in PKCS8 format, as Base64 text
 */
@Validated
@ConfigurationProperties("app.security.token")
public record TokenProperties(
        @NotBlank String privateKey,
        @NotNull Duration expiration,
        @NotBlank @Size(min = 32) String orderServiceSecret) {

    /** Without the secrets. */
    @Override
    public String toString() {
        return "TokenProperties[expiration=" + expiration + "]";
    }
}
