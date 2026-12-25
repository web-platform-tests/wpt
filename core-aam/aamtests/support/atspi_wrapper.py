from __future__ import annotations
from __future__ import annotations
from typing import Any, Callable, Optional, List, Dict, TypedDict

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib

from .api_wrapper import ApiWrapper


class HeaderCellIds(TypedDict):
    row: List[str]
    column: List[str]

# The roles browsers use for the root of a web document.
DOCUMENT_ROLES = [Atspi.Role.DOCUMENT_WEB, Atspi.Role.DOCUMENT_FRAME]

# The document attributes browsers use to expose the url of a web document.
# Firefox uses "DocURL", Chromium family browsers use "URI".
DOCUMENT_URL_ATTRIBUTES = ["DocURL", "URI"]


class AtspiWrapper(ApiWrapper[Atspi.Accessible, Atspi.Event]):

    @property
    def api_name(self) -> str:
        return "ATSPI"

    def __getattr__(self, name: str) -> Any:
        return getattr(Atspi, name)

    def get_attribute(self, node: Atspi.Accessible, name: str) -> Optional[str]:
        """Return the given attribute of the node, or None if it has none."""
        return Atspi.Accessible.get_attributes(node).get(name)

    def get_dom_id(self, node: Atspi.Accessible) -> Optional[str]:
        """Return the DOM id of the given node, or None if it has none."""
        return self.get_attribute(node, "id")

    def get_relations_dictionary_helper(
        self, node: Atspi.Accessible
    ) -> Dict[str, List[str]]:
        """
        :returns: A dictionary with relations as keys and the values, DOM ids.
        """
        relations_dict: Dict[str, List[str]] = {}
        relations = Atspi.Accessible.get_relation_set(node)
        for relation in relations:
            name = relation.get_relation_type().value_name.removeprefix("ATSPI_")
            relations_dict[name] = []
            num_targets = relation.get_n_targets()

            for i in range(num_targets):
                target = relation.get_target(i)
                relations_dict[name].append(self.get_dom_id(target) or "[unknown id]")

        return relations_dict

    def assert_aria_details_relations(
        self,
        source_nodes: List[Atspi.Accessible],
        details_node: Atspi.Accessible,
    ) -> None:
        """Assert the complete aria-details relation mapping between the source and details nodes.

        This helper asserts a many-to-one mapping i.e, every source node must
        expose RELATION_DETAILS pointing to only the details node. The details node
        must expose RELATION_DETAILS_FOR pointing exactly to all source nodes.

        Spec: https://w3c.github.io/aria/core-aam/#ariaDetails
        Relation: RELATION_DETAILS: points to accessible nodes matching IDREFs,
        if the referenced objects are in the accessibility tree.
        Reverse Relation: RELATION_DETAILS_FOR: points to element.

        :param source_nodes: Nodes expected to expose the forward relation.
        :param details_node: Node expected to be the endpoint of the forward
            relations and to expose the reverse relation.
        """
        details_id = self.get_dom_id(details_node)
        source_ids = [self.get_dom_id(node) for node in source_nodes]

        for source_node in source_nodes:
            relations = self.get_relations_dictionary_helper(source_node)
            assert "RELATION_DETAILS" in relations
            assert relations["RELATION_DETAILS"] == [details_id]

        reverse_relations = self.get_relations_dictionary_helper(details_node)
        assert "RELATION_DETAILS_FOR" in reverse_relations
        assert sorted(reverse_relations["RELATION_DETAILS_FOR"]) == sorted(source_ids)

    def assert_no_aria_details_relation(self, node: Atspi.Accessible) -> None:
        """Assert that the given node has no aria-details relation mapping.

        Spec: https://w3c.github.io/aria/core-aam/#ariaDetails
        Relation: RELATION_DETAILS: points to accessible nodes matching IDREFs,
        if the referenced objects are in the accessibility tree.
        """
        relations = self.get_relations_dictionary_helper(node)
        assert "RELATION_DETAILS" not in relations

    def get_header_cell_ids(self, cell: Atspi.Accessible) -> HeaderCellIds:
        """Return the DOM ids of the header cells of the given cell."""
        cell_iface = self.Accessible.get_table_cell(cell)
        assert cell_iface is not None
        header_ids: HeaderCellIds = {"row": [], "column": []}
        for header in self.TableCell.get_row_header_cells(cell_iface) or []:
            header_id = self.get_dom_id(header)
            if header_id:
                header_ids["row"].append(header_id)
        for header in self.TableCell.get_column_header_cells(cell_iface) or []:
            header_id = self.get_dom_id(header)
            if header_id:
                header_ids["column"].append(header_id)
        return header_ids

    def get_interface(self, node, interface_name):
        """ Retrieves an interface object based on the provided name.

        :returns: An interface object returned by corresponding Accessible API.
        """
        interface_map = {
            # NOTE: Please add new ATK/ATSPI interfaces and their corresponding
            # Accessible API functions here as needed for testing.
            "AtkTable": Atspi.Accessible.get_table_iface,
            "AtkTableCell": Atspi.Accessible.get_table_cell,
        }

        if interface_name not in interface_map:
            raise ValueError(
                f"Unknown or unsupported interface: '{interface_name}'. "
                f"If this is a valid interface, please register it in the "
                f"`interface_map` inside `atspi_wrapper.py`."
            )

        get_interface_fn = interface_map[interface_name]
        return get_interface_fn(node)

    def get_state_list_helper(self, node: Atspi.Accessible) -> List[str]:
        """
        :returns: A list of states for this Atspi.Accessible.
        """
        state_list = Atspi.Accessible.get_state_set(node).get_states()
        return [state.value_name.removeprefix("ATSPI_") for state in state_list]

    def assert_aria_expanded_true(self, node: Atspi.Accessible) -> None:
        """Assert that the given node has the aria-expanded=true mapping.

        Spec: https://w3c.github.io/aria/core-aam/#ariaExpandedTrue
        State: STATE_EXPANDABLE
        State: STATE_EXPANDED
        """
        states = self.get_state_list_helper(node)
        assert "STATE_EXPANDABLE" in states
        assert "STATE_EXPANDED" in states

    def assert_aria_expanded_false(self, node: Atspi.Accessible) -> None:
        """Assert that the given node has the aria-expanded=false mapping.

        Spec: https://w3c.github.io/aria/core-aam/#ariaExpandedFalse
        State: STATE_EXPANDABLE
        State: STATE_EXPANDED not exposed
        """
        states = self.get_state_list_helper(node)
        assert "STATE_EXPANDABLE" in states
        assert "STATE_EXPANDED" not in states

    def assert_aria_expanded_undefined(self, node: Atspi.Accessible) -> None:
        """Assert that the given node has the aria-expanded=undefined mapping.

        Spec: https://w3c.github.io/aria/core-aam/#ariaExpandedUndefined
        ATK / AT-SPI: Not mapped
        """
        states = self.get_state_list_helper(node)
        assert "STATE_EXPANDABLE" not in states
        assert "STATE_EXPANDED" not in states

    def _find_browser(self) -> Optional[Atspi.Accessible]:
        if self.pid and self.pid != 0:
            return self._find_browser_by_pid()
        else:
            return self._find_browser_by_name()

    def _find_browser_by_pid(self) -> Optional[Atspi.Accessible]:
        """Find the Atspi.Accessible representing the browser.

        :param pid: The PID of the browser.
        :return: Atspi.Accessible or None.
        """
        desktop = Atspi.get_desktop(0)
        child_count = Atspi.Accessible.get_child_count(desktop)
        for i in range(child_count):
            app = Atspi.Accessible.get_child_at_index(desktop, i)
            if self.pid == Atspi.Accessible.get_process_id(app):
                return app
        return None

    def _find_browser_by_name(self) -> Optional[Atspi.Accessible]:
        """Find the Atspi.Accessible representing the browser.

        :param name: The name of the browser.
        :return: Atspi.Accessible or None.
        """
        desktop = Atspi.get_desktop(0)
        child_count = Atspi.Accessible.get_child_count(desktop)
        for i in range(child_count):
            app = Atspi.Accessible.get_child_at_index(desktop, i)
            full_app_name = Atspi.Accessible.get_name(app)
            if self.product_name in full_app_name.lower():
                return app
        return None

    def _find_tab(self) -> Optional[Atspi.Accessible]:
        """Find the document with the test url. Only returns it when it is ready.

        :return: Atspi.Accessible representing test document or None.
        """
        for document in self._find_documents():
            if self._is_ready(document, self.test_url):
                return document

        return None

    def _find_documents(self) -> List[Atspi.Accessible]:
        """Find the web documents the browser exposes.

        :return: A list of Atspi.Accessible, which may be empty.
        """
        documents = self._query_documents(self.root)
        if documents is None:
            documents = self._walk_documents(self.root)

        return documents

    def _query_documents(
        self, root: Atspi.Accessible
    ) -> Optional[List[Atspi.Accessible]]:
        """Find the web documents in a subtree with the Collection interface.

        The Collection interface lets the browser do the searching, which saves
        walking the whole tree over the bus.

        :param root: The root node to search from.
        :return: A list of Atspi.Accessible, or None if the browser does not
                 answer Collection queries.
        """
        collection = Atspi.Accessible.get_collection_iface(root)
        if not collection:
            return None

        rule = Atspi.MatchRule.new(
            Atspi.StateSet.new([]),
            Atspi.CollectionMatchType.ALL,
            {},
            Atspi.CollectionMatchType.ALL,
            DOCUMENT_ROLES,
            Atspi.CollectionMatchType.ANY,
            [],
            Atspi.CollectionMatchType.ALL,
            False,
        )

        try:
            return Atspi.Collection.get_matches(
                collection, rule, Atspi.CollectionSortOrder.CANONICAL, 0, True
            )
        except GLib.Error:
            return None

    def _walk_documents(self, root: Atspi.Accessible) -> List[Atspi.Accessible]:
        """Find the web documents in a subtree by walking the tree.

        :param root: The root node to search from.
        :return: A list of Atspi.Accessible, which may be empty.
        """
        documents = []
        stack = [root]
        while stack:
            node = stack.pop()
            if Atspi.Accessible.get_role(node) in DOCUMENT_ROLES:
                documents.append(node)
                continue

            for i in range(Atspi.Accessible.get_child_count(node)):
                child = Atspi.Accessible.get_child_at_index(node, i)
                stack.append(child)

        return documents

    def _is_ready(self, document: Atspi.Accessible, url: str) -> bool:
        """Test whether a document is the test document, fully loaded.

        :param document: Atspi.Accessible representing a web document.
        :param url: The url of the test.
        :return: Boolean.
        """
        # Firefox uses the "BUSY" state to indicate the page is not ready.
        if self.product_name == "firefox":
            state_set = Atspi.Accessible.get_state_set(document)
            if Atspi.StateSet.contains(state_set, Atspi.StateType.BUSY):
                return False

        # The url tells the test document apart from the other documents the
        # browser exposes, such as one a previous navigation left behind.
        # Chromium family browsers do not use "BUSY", but only expose the url
        # once the document can be queried. If it is not here, we need to query
        # for a new accessible object.
        return self._document_url(document) == url

    def _document_url(self, document: Atspi.Accessible) -> Optional[str]:
        """Get the url a web document was loaded from.

        :param document: Atspi.Accessible representing a web document.
        :return: The url, or None if the document does not expose one.
        """
        document_iface = Atspi.Accessible.get_document_iface(document)
        if not document_iface:
            return None

        attributes = Atspi.Document.get_document_attributes(document_iface)
        for name in DOCUMENT_URL_ATTRIBUTES:
            if name in attributes:
                return attributes[name]

        return None

    def _find_node_by_id(
        self, root: Atspi.Accessible, dom_id: str
    ) -> Optional[Atspi.Accessible]:
        """Find the Atspi.Accessible with a specified dom_id.

        :param root: The root node to search from.
        :param dom_id: The dom ID.
        :return: Atspi.Accessible or None if not found.
        """
        stack = [root]
        while stack:
            node = stack.pop()
            attributes = Atspi.Accessible.get_attributes(node)
            if "id" in attributes and attributes["id"] == dom_id:
                return node

            for i in range(Atspi.Accessible.get_child_count(node)):
                child = Atspi.Accessible.get_child_at_index(node, i)
                stack.append(child)

        return None

    def expect_event(
        self, event_name: str, dom_id: str, action: Callable[[], None]
    ) -> Atspi.Event:
        """See `ApiWrapper.expect_event()`."""
        matched: List[Atspi.Event] = []

        def callback(event: Atspi.Event) -> None:
            if self.get_dom_id(event.source) != dom_id:
                return
            matched.append(event)

        listener = Atspi.EventListener.new(callback)
        listener.register(event_name)

        try:
            # Main loop context.
            context = GLib.MainContext.default()
            def get_event() -> Optional[Atspi.Event]:
                # Check if events are ready to be processed.
                while context.iteration(False):
                    pass
                return matched[0] if matched else None

            action()

            return self._poll_for(
                get_event,
                f"Timed out waiting for AT-SPI event '{event_name}'"
                f" on node with id '{dom_id}'",
            )
        finally:
            listener.deregister(event_name)

    def expect_events(
        self, event_names: List[str], minimum: int, action: Callable[[], None]
    ) -> List[Atspi.Event]:
        """See `ApiWrapper.expect_events()`."""
        events: List[Atspi.Event] = []

        def callback(event: Atspi.Event) -> None:
            events.append(event)

        listener = Atspi.EventListener.new(callback)

        for event_name in event_names:
            listener.register(event_name)

        try:
            # Main loop context.
            context = GLib.MainContext.default()

            def get_events() -> Optional[List[Atspi.Event]]:
                # Check if events are ready to be processed.
                while context.iteration(False):
                    pass

                return events if len(events) >= minimum else None

            action()

            return self._poll_for(
                get_events,
                f"Timed out waiting for at least {minimum} AT-SPI event(s)'"
            )
        finally:
            for event_name in event_names:
                listener.deregister(event_name)
