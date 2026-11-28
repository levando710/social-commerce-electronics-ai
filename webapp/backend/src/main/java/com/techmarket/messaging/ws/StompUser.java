package com.techmarket.messaging.ws;

import com.techmarket.common.security.AuthUser;

import java.security.Principal;

/** Principal của phiên STOMP; tên = userId để dùng với /user/{id}/queue/**. */
public record StompUser(AuthUser user) implements Principal {

    @Override
    public String getName() {
        return String.valueOf(user.id());
    }
}
