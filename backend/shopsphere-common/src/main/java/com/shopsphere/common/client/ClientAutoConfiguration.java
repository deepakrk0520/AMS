package com.shopsphere.common.client;

import java.time.Duration;
import java.util.List;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.micrometer.core.instrument.MeterRegistry;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.autoconfigure.condition.ConditionalOnClass;
import org.springframework.boot.http.client.ClientHttpRequestFactoryBuilder;
import org.springframework.boot.http.client.ClientHttpRequestFactorySettings;
import org.springframework.cloud.client.loadbalancer.LoadBalancerClient;
import org.springframework.cloud.client.loadbalancer.LoadBalancerInterceptor;
import org.springframework.context.annotation.Bean;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.ClientHttpRequestInterceptor;
import org.springframework.http.client.InterceptingClientHttpRequestFactory;
import org.springframework.http.converter.FormHttpMessageConverter;
import org.springframework.security.authentication.AnonymousAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.authority.AuthorityUtils;
import org.springframework.security.oauth2.client.AuthorizedClientServiceOAuth2AuthorizedClientManager;
import org.springframework.security.oauth2.client.OAuth2AuthorizedClientProviderBuilder;
import org.springframework.security.oauth2.client.OAuth2AuthorizedClientService;
import org.springframework.security.oauth2.client.endpoint.RestClientClientCredentialsTokenResponseClient;
import org.springframework.security.oauth2.client.http.OAuth2ErrorResponseErrorHandler;
import org.springframework.security.oauth2.client.registration.ClientRegistrationRepository;
import org.springframework.security.oauth2.client.web.client.OAuth2ClientHttpRequestInterceptor;
import org.springframework.security.oauth2.core.http.converter.OAuth2AccessTokenResponseHttpMessageConverter;
import org.springframework.web.client.RestClient;

/** Active in every service that calls others: it has the OAuth2 client and the load balancer. */
@AutoConfiguration
@ConditionalOnClass({ LoadBalancerClient.class, OAuth2ClientHttpRequestInterceptor.class })
public class ClientAutoConfiguration {

    @Bean
    ServiceClients serviceClients(ObjectProvider<RestClient.Builder> restClients, LoadBalancerClient loadBalancer,
            ClientRegistrationRepository registrations, OAuth2AuthorizedClientService tokens, ObjectMapper json,
            MeterRegistry metrics, @Value("${spring.application.name}") String self,
            @Value("${app.clients.connect-timeout}") Duration connectTimeout,
            @Value("${app.clients.read-timeout}") Duration readTimeout) {
        ClientHttpRequestFactory plain = ClientHttpRequestFactoryBuilder.jdk().build(ClientHttpRequestFactorySettings
                .defaults().withConnectTimeout(connectTimeout).withReadTimeout(readTimeout));
        // Inside of the retry, so that every try gets a valid token and a newly chosen instance.
        ClientHttpRequestFactory connections = new InterceptingClientHttpRequestFactory(plain,
                List.of(signIn(self, registrations, tokens, plain), new LoadBalancerInterceptor(loadBalancer)));
        return new ServiceClients(restClients, connections, json, metrics);
    }

    /**
     * The service calls others in its own name, not in the name of the customer (OAuth2 Client Credentials). The
     * token is kept until it expires, or until somebody refuses it.
     */
    private static ClientHttpRequestInterceptor signIn(String self, ClientRegistrationRepository registrations,
            OAuth2AuthorizedClientService tokens, ClientHttpRequestFactory connections) {
        var manager = new AuthorizedClientServiceOAuth2AuthorizedClientManager(registrations, tokens);
        manager.setAuthorizedClientProvider(OAuth2AuthorizedClientProviderBuilder.builder()
                .clientCredentials(grant -> grant.accessTokenResponseClient(tokenEndpoint(connections))).build());
        Authentication service = new AnonymousAuthenticationToken(self, self,
                AuthorityUtils.createAuthorityList("SERVICE"));
        OAuth2ClientHttpRequestInterceptor interceptor = new OAuth2ClientHttpRequestInterceptor(manager);
        interceptor.setClientRegistrationIdResolver(request -> self);
        interceptor.setPrincipalResolver(request -> service);
        interceptor.setAuthorizationFailureHandler(
                OAuth2ClientHttpRequestInterceptor.authorizationFailureHandler(tokens));
        return interceptor;
    }

    /** The same as the default, but with our time limits. */
    private static RestClientClientCredentialsTokenResponseClient tokenEndpoint(ClientHttpRequestFactory connections) {
        var endpoint = new RestClientClientCredentialsTokenResponseClient();
        endpoint.setRestClient(RestClient.builder()
                .requestFactory(connections)
                .messageConverters(List.of(new FormHttpMessageConverter(),
                        new OAuth2AccessTokenResponseHttpMessageConverter()))
                .defaultStatusHandler(new OAuth2ErrorResponseErrorHandler())
                .build());
        return endpoint;
    }
}
