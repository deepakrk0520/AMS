package com.shopsphere.api.controller;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import com.shopsphere.api.security.SecurityConfig;
import com.shopsphere.api.security.SecurityErrorHandlers;
import com.shopsphere.api.user.UserRepository;

@WebMvcTest(HealthController.class)
@Import({ SecurityConfig.class, SecurityErrorHandlers.class })
@TestPropertySource(properties = "app.security.jwt.secret=test-only-secret-test-only-secret-0123456789")
class HealthControllerTest {

    @Autowired
    private MockMvc mockMvc;
    @MockitoBean
    private UserRepository users;

    @Test
    void healthReturnsUp() throws Exception {
        mockMvc.perform(get("/api/v1/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"));
    }
}
