package com.techmarket.user.service;

/** Locking or unlocking an account changes whether all of its posts may be shown. */
public record UserPostAccessChangedEvent(long userId) {
}
