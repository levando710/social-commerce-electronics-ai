package com.techmarket.group.service;

/** A group change can affect the index eligibility of all of its posts. */
public record GroupPostAccessChangedEvent(long groupId) {
}
