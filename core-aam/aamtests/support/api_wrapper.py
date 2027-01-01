import abc
import time
from typing import Any, Callable, Generic, List, Optional, TypeVar

ApiEvent = TypeVar('ApiEvent')
ApiNode = TypeVar('ApiNode')
PollResult = TypeVar('PollResult')

class ApiWrapper(Generic[ApiNode, ApiEvent], abc.ABC):
    def __init__(self, pid: int, product_name: str, timeout: float) -> None:
        """Setup for accessibility API testing.

        :pid: The PID of the process which exposes the accessibility API.
        :product_name: The name of the browser, used to find the browser in the accessibility API.
        :timeout: The timeout the test harness has set for this test, local timeouts can be set based on it.
        """
        self.product_name: str = product_name
        self.pid: int = pid
        self.root: Optional[Any] = None
        self.document: Optional[ApiNode] = None
        self.test_url: Optional[str] = None
        self.timeout: float = timeout

        self.root = self._find_browser()

        if not self.root:
            raise Exception(
                f"Couldn't find browser {self.product_name} in accessibility API {self.api_name}."
            )

    @property
    @abc.abstractmethod
    def api_name(self) -> str:
        pass

    @abc.abstractmethod
    def _find_browser(self) -> Optional[ApiNode]:
        pass

    @abc.abstractmethod
    def _find_tab(self) -> Optional[ApiNode]:
        """Find the tab with the test url. Only returns it once it's ready.

        :return: The node representing the test document, or None.
        """
        pass

    @abc.abstractmethod
    def _find_node_by_id(self, root: ApiNode, dom_id: str) -> Optional[ApiNode]:
        """Find the node with a specified dom_id.

        :param root: The root node to search from.
        :param dom_id: The DOM identifier.
        :return: The node, or None if not found.
        """
        pass

    def _poll_for(self, find: Callable[[], Optional[PollResult]], error: str) -> PollResult:
        """Poll until the `find` function returns something.

        :param url: The url of the test.
        :return: Whatever find returns.
        """
        found = find()
        stop = time.time() + self.timeout
        while not found:
            if time.time() > stop:
                raise TimeoutError(error)
            time.sleep(0.01)
            found = find()

        return found

    def _ensure_document(self, url: str) -> None:
        """Ensure the cached document corresponds to the given test url.

        Finds the tab for `url` and caches its document if this is
        the first call or if the url has changed.

        :param url: The url of the test.
        """
        if self.test_url != url or not self.document:
            self.test_url = url
            self.document = self._poll_for(
                self._find_tab, f"Timeout looking for url: {self.test_url}"
            )

    def find_node(self, dom_id: str, url: str) -> ApiNode:
        """Find the node under test with a specified dom_id.

        :param dom_id: The DOM identifier.
        :param url: The url of the test.
        """
        self._ensure_document(url)

        return self._poll_for(
            lambda: self._find_node_by_id(self.document, dom_id),
            f"Timeout looking for node with id '{dom_id}' in accessibility API {self.api_name}.",
        )

    def assert_node_not_in_tree(self, url: str, dom_id: str) -> None:
        """Assert that no accessible node exists for the given DOM id.

        Returns immediately if the node is already absent; otherwise waits for
        a bounded time for it to disappear from the accessibility tree.

        :param url: The url of the test.
        :param dom_id: The DOM identifier.
        """
        self._ensure_document(url)

        deadline = time.time() + self.timeout / 10
        while True:
            node = self._find_node_by_id(self.document, dom_id)
            if node is None:
                return
            if time.time() > deadline:
                raise AssertionError(f"unexpected accessible found for id '{dom_id}'")
            time.sleep(0.01)

    def expect_event(self, event_name: str, dom_id: str, action: Callable[[], None]) -> ApiEvent:
        """Watch for an accessibility API event around a triggering action.

        Starts watching for `event_name`, calls `action` and waits for the event.

        :param event_name: Name of the event.
        :param dom_id: Node's DOM identifier.
        :param action: Action to be called, it'll trigger the event.
        :return: The API's event object.
        """
        raise NotImplementedError(f"{self.api_name} does not support `expect_event()` yet")

    def expect_events(self, event_names: List[str], minimum: int, action: Callable[[], None]) -> List[ApiEvent]:
        """Watch for multiple accessibility API events around a triggering action.

        Starts watching for each event in `event_names`, calls `action` and
        waits until at least `minimum` events have been received.

        :param event_names: Names of the events to watch for.
        :param minimum: Minimum number of events to wait for.
        :param action: Action to be called, it'll trigger the events.
        :return: The API's event objects, in the order they were received.
        """
        raise NotImplementedError(f"{self.api_name} does not support `expect_events()` yet")
