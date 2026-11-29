# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 0 |
| Low | 0 |
| Informational | 4 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Medium | Exceeded High | http://engine:8100 | Percentage of responses with status code 4xx | 87 % |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 39    |
| Info | Informational |  | Percentage of network failures | 1 % |
| Info | Informational | http://engine:8100 | Percentage of responses with status code 3xx | 12 % |
| Info | Informational | http://engine:8100 | Percentage of endpoints with content type application/json | 51 % |
| Info | Informational | http://engine:8100 | Percentage of endpoints with content type application/problem+json | 43 % |
| Info | Informational | http://engine:8100 | Percentage of endpoints with method GET | 75 % |
| Info | Informational | http://engine:8100 | Percentage of endpoints with method POST | 21 % |
| Info | Informational | http://engine:8100 | Percentage of endpoints with method PUT | 3 % |
| Info | Informational | http://engine:8100 | Count of total endpoints | 60    |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| A Client Error response code was returned by the server | Informational | 68 |
| Non-Storable Content | Informational | Systemic |
| Session Management Response Identified | Informational | 1 |
| Storable and Cacheable Content | Informational | 1 |




## Alert Detail



### [ A Client Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Informational (High)

### Description

A response code of 403 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://engine:8100
  * Node Name: `http://engine:8100`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/
  * Node Name: `http://engine:8100/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/303950682914687150
  * Node Name: `http://engine:8100/303950682914687150`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth
  * Node Name: `http://engine:8100/auth`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/
  * Node Name: `http://engine:8100/auth/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/6743657462916205438
  * Node Name: `http://engine:8100/auth/6743657462916205438`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/actuator/health
  * Node Name: `http://engine:8100/auth/actuator/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/callback%3Fcode=code&state=%2523set%2528%2524engine%253D%2522%2522%2529%250A%2523set%2528%2524proc%253D%2524engine.getClass%2528%2529.forName%2528%2522java.lang.Runtime%2522%2529.getRuntime%2528%2529.exec%2528%2522sleep+15%2522%2529%2529%250A%2523set%2528%2524null%253D%2524proc.waitFor%2528%2529%2529%250A%2524%257Bnull%257D&error=error
  * Node Name: `http://engine:8100/auth/callback (code,error,state)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://engine:8100/auth/end-session
  * Node Name: `http://engine:8100/auth/end-session`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/end-session/
  * Node Name: `http://engine:8100/auth/end-session/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/end-session/4945856499463631870
  * Node Name: `http://engine:8100/auth/end-session/4945856499463631870`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/login%3Freturn_to=return_to&mode=www.google.com%252F&reauth=reauth&prompt=login
  * Node Name: `http://engine:8100/auth/login (mode,prompt,reauth,return_to)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://engine:8100/auth/login%3Freturn_to=return_to&mode=http%253A%252F%252Fwww.google.com%252F&reauth=reauth&prompt=login
  * Node Name: `http://engine:8100/auth/login (mode,prompt,reauth,return_to)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://engine:8100/content
  * Node Name: `http://engine:8100/content`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/content/
  * Node Name: `http://engine:8100/content/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/content/127539954011656875
  * Node Name: `http://engine:8100/content/127539954011656875`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId
  * Node Name: `http://engine:8100/content/artifactId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId
  * Node Name: `http://engine:8100/content/artifactId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId/
  * Node Name: `http://engine:8100/content/artifactId/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId/6630167995804183206
  * Node Name: `http://engine:8100/content/artifactId/6630167995804183206`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId/files/
  * Node Name: `http://engine:8100/content/artifactId/files/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId/files/7619613769933652324
  * Node Name: `http://engine:8100/content/artifactId/files/7619613769933652324`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId/files/path
  * Node Name: `http://engine:8100/content/artifactId/files/path`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId/files/path/
  * Node Name: `http://engine:8100/content/artifactId/files/path/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/facts
  * Node Name: `http://engine:8100/facts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/facts/
  * Node Name: `http://engine:8100/facts/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/facts/1013970844048306787
  * Node Name: `http://engine:8100/facts/1013970844048306787`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId
  * Node Name: `http://engine:8100/facts/factSlotId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId
  * Node Name: `http://engine:8100/facts/factSlotId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId%3FvalidAsOf=validAsOf&knownAsOf=knownAsOf
  * Node Name: `http://engine:8100/facts/factSlotId (knownAsOf,validAsOf)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId%3FvalidAsOf=http%253A%252F%252Fwww.google.com%252F&knownAsOf=knownAsOf
  * Node Name: `http://engine:8100/facts/factSlotId (knownAsOf,validAsOf)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId/
  * Node Name: `http://engine:8100/facts/factSlotId/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId/3437109028023302446
  * Node Name: `http://engine:8100/facts/factSlotId/3437109028023302446`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews
  * Node Name: `http://engine:8100/reviews`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/
  * Node Name: `http://engine:8100/reviews/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/4081786242871349370
  * Node Name: `http://engine:8100/reviews/4081786242871349370`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches
  * Node Name: `http://engine:8100/reviews/batches`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/
  * Node Name: `http://engine:8100/reviews/batches/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/1001932123852017103
  * Node Name: `http://engine:8100/reviews/batches/1001932123852017103`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/reviewBatchId
  * Node Name: `http://engine:8100/reviews/batches/reviewBatchId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/reviewBatchId/
  * Node Name: `http://engine:8100/reviews/batches/reviewBatchId/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/reviewBatchId/8820621987230054832
  * Node Name: `http://engine:8100/reviews/batches/reviewBatchId/8820621987230054832`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/reviewItemId
  * Node Name: `http://engine:8100/reviews/reviewItemId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/reviews/reviewItemId
  * Node Name: `http://engine:8100/reviews/reviewItemId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/reviews/reviewItemId/
  * Node Name: `http://engine:8100/reviews/reviewItemId/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/session
  * Node Name: `http://engine:8100/session`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/session
  * Node Name: `http://engine:8100/session`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/session/
  * Node Name: `http://engine:8100/session/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/session/2178184791241197520
  * Node Name: `http://engine:8100/session/2178184791241197520`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/auth/logout
  * Node Name: `http://engine:8100/auth/logout`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://engine:8100/auth/logout
  * Node Name: `http://engine:8100/auth/logout`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/auth/logout/
  * Node Name: `http://engine:8100/auth/logout/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/computeMetadata/v1/
  * Node Name: `http://engine:8100/computeMetadata/v1/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId/commits
  * Node Name: `http://engine:8100/facts/factSlotId/commits ()({artifact_created_at,assertion_created_at,change_reason,evidence_refs:[],expected_current_version_id,idempotency_key,review_decision_id,source_received_at,temporal:{John Doe},valid_from,valid_to,value})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId/commits
  * Node Name: `http://engine:8100/facts/factSlotId/commits ()({artifact_created_at,assertion_created_at,change_reason,evidence_refs:[],expected_current_version_id,idempotency_key,review_decision_id,source_received_at,temporal:{John Doe},valid_from,valid_to,value})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId/commits/
  * Node Name: `http://engine:8100/facts/factSlotId/commits/ ()({artifact_created_at,assertion_created_at,change_reason,evidence_refs:[],expected_current_version_id,idempotency_key,review_decision_id,source_received_at,temporal:{John Doe},valid_from,valid_to,value})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/latest/meta-data/
  * Node Name: `http://engine:8100/latest/meta-data/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/metadata/instance
  * Node Name: `http://engine:8100/metadata/instance`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/metadata/v1
  * Node Name: `http://engine:8100/metadata/v1`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/opc/v1/instance/
  * Node Name: `http://engine:8100/opc/v1/instance/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/opc/v2/instance/
  * Node Name: `http://engine:8100/opc/v2/instance/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/openstack/latest/meta_data.json
  * Node Name: `http://engine:8100/openstack/latest/meta_data.json`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/reviewBatchId/decisions
  * Node Name: `http://engine:8100/reviews/batches/reviewBatchId/decisions ()({decisions:[{action,assertion_version,corrected_assertion_id,corrected_value,decided_at,event_sha256,evidence,id,reason_code,review_batch_id,review_item_id,reviewer_comment,reviewer_principal_id,stale}]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/reviewBatchId/decisions
  * Node Name: `http://engine:8100/reviews/batches/reviewBatchId/decisions ()({decisions:[{action,assertion_version,corrected_assertion_id,corrected_value,decided_at,event_sha256,evidence,id,reason_code,review_batch_id,review_item_id,reviewer_comment,reviewer_principal_id,stale}]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/reviews/batches/reviewBatchId/decisions/
  * Node Name: `http://engine:8100/reviews/batches/reviewBatchId/decisions/ ()({decisions:[{action,assertion_version,corrected_assertion_id,corrected_value,decided_at,event_sha256,evidence,id,reason_code,review_batch_id,review_item_id,reviewer_comment,reviewer_principal_id,stale}]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/session/active-knowledge-base
  * Node Name: `http://engine:8100/session/active-knowledge-base ()({active_knowledge_base,contract})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/session/active-knowledge-base
  * Node Name: `http://engine:8100/session/active-knowledge-base ()({active_knowledge_base,contract})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://engine:8100/session/active-knowledge-base/
  * Node Name: `http://engine:8100/session/active-knowledge-base/ ()({active_knowledge_base,contract})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``


Instances: 68

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Non-Storable Content ](https://www.zaproxy.org/docs/alerts/10049/)



##### Informational (Medium)

### Description

The response contents are not storable by caching components such as proxy servers. If the response does not contain sensitive, personal or user-specific information, it may benefit from being stored and cached, to improve performance.

* URL: http://engine:8100/auth/end-session/return
  * Node Name: `http://engine:8100/auth/end-session/return`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://engine:8100/content/artifactId
  * Node Name: `http://engine:8100/content/artifactId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/reviews/reviewItemId
  * Node Name: `http://engine:8100/reviews/reviewItemId`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://engine:8100/auth/logout
  * Node Name: `http://engine:8100/auth/logout`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://engine:8100/facts/factSlotId/commits
  * Node Name: `http://engine:8100/facts/factSlotId/commits ()({artifact_created_at,assertion_created_at,change_reason,evidence_refs:[],expected_current_version_id,idempotency_key,review_decision_id,source_received_at,temporal:{John Doe},valid_from,valid_to,value})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``

Instances: Systemic


### Solution

The content may be marked as storable by ensuring that the following conditions are satisfied:
The request method must be understood by the cache and defined as being cacheable ("GET", "HEAD", and "POST" are currently defined as cacheable)
The response status code must be understood by the cache (one of the 1XX, 2XX, 3XX, 4XX, or 5XX response classes are generally understood)
The "no-store" cache directive must not appear in the request or response header fields
For caching by "shared" caches such as "proxy" caches, the "private" response directive must not appear in the response
For caching by "shared" caches such as "proxy" caches, the "Authorization" header field must not appear in the request, unless the response explicitly allows it (using one of the "must-revalidate", "public", or "s-maxage" Cache-Control response directives)
In addition to the conditions above, at least one of the following conditions must also be satisfied by the response:
It must contain an "Expires" header field
It must contain a "max-age" response directive
For "shared" caches such as "proxy" caches, it must contain a "s-maxage" response directive
It must contain a "Cache Control Extension" that allows it to be cached
It must have a status code that is defined as cacheable by default (200, 203, 204, 206, 300, 301, 404, 405, 410, 414, 501).

### Reference


* [ https://datatracker.ietf.org/doc/html/rfc7234 ](https://datatracker.ietf.org/doc/html/rfc7234)
* [ https://datatracker.ietf.org/doc/html/rfc7231 ](https://datatracker.ietf.org/doc/html/rfc7231)
* [ https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html ](https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html)


#### CWE Id: [ 524 ](https://cwe.mitre.org/data/definitions/524.html)


#### WASC Id: 13

#### Source ID: 3

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://engine:8100/auth/login%3Freturn_to=return_to&mode=redirect&reauth=reauth&prompt=login
  * Node Name: `http://engine:8100/auth/login (mode,prompt,reauth,return_to)`
  * Method: `GET`
  * Parameter: `__Host-nebula_login`
  * Attack: ``
  * Evidence: `__Host-nebula_login`
  * Other Info: `cookie:__Host-nebula_login`


Instances: 1

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3

### [ Storable and Cacheable Content ](https://www.zaproxy.org/docs/alerts/10049/)



##### Informational (Medium)

### Description

The response contents are storable by caching components such as proxy servers, and may be retrieved directly from the cache, rather than from the origin server by the caching servers, in response to similar requests from other users. If the response data is sensitive, personal or user-specific, this may result in sensitive information being leaked. In some cases, this may even result in a user gaining complete control of the session of another user, depending on the configuration of the caching components in use in their environment. This is primarily an issue where "shared" caching servers such as "proxy" caches are configured on the local network. This configuration is typically found in corporate or educational environments, for instance.

* URL: http://engine:8100/health
  * Node Name: `http://engine:8100/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: `In the absence of an explicitly specified caching lifetime directive in the response, a liberal lifetime heuristic of 1 year was assumed. This is permitted by rfc7234.`


Instances: 1

### Solution

Validate that the response does not contain sensitive, personal or user-specific information. If it does, consider the use of the following HTTP response headers, to limit, or prevent the content being stored and retrieved from the cache by another user:
Cache-Control: no-cache, no-store, must-revalidate, private
Pragma: no-cache
Expires: 0
This configuration directs both HTTP 1.0 and HTTP 1.1 compliant caching servers to not store the response, and to not retrieve the response (without validation) from the cache, in response to a similar request.

### Reference


* [ https://datatracker.ietf.org/doc/html/rfc7234 ](https://datatracker.ietf.org/doc/html/rfc7234)
* [ https://datatracker.ietf.org/doc/html/rfc7231 ](https://datatracker.ietf.org/doc/html/rfc7231)
* [ https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html ](https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html)


#### CWE Id: [ 524 ](https://cwe.mitre.org/data/definitions/524.html)


#### WASC Id: 13

#### Source ID: 3


