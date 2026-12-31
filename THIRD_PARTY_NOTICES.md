# Third-party notices

The **software** in this repository is under the MIT licence (`LICENSE`). The **data** bundled in a release is not covered by that licence. That data is:

- the education estates (`ESTATES/education-gen1`, `ESTATES/education-gen2`);
- the experiential checkpoints (`ESTATES/exports`);
- the language data (`NLTK_DATA`).

Each data component keeps its own terms, set out below. This is a good-faith record of the terms as found. It is not legal advice.

## How the texts are changed

Every education text is changed in the same ways:

- it is converted from its source format to plain text, with markup removed;
- it is excerpted;
- it is split into paragraphs and passages;
- each word form and gap string is stored as a reversible iterator certificate, with each passage kept as a thread of addresses that rebuilds the excerpt exactly;
- derived symbol annotations and counts are added.

Once stored, each excerpt is reproduced exactly; it can be rebuilt and checked against its checksum.

## Education corpus: summary

These figures come from the sealed `education-gen2`. `education-gen1` has the same sources and passages.

| Source | Terms as recorded | Sources | Passages | Word occurrences |
|---|---|---|---|---|
| Project Gutenberg | Public domain in the USA (Project Gutenberg) | 87 | 412 | 580,910 (43.3%) |
| Wikipedia | CC BY-SA 4.0 (Wikipedia) | 81 | 228 | 283,426 (21.1%) |
| OpenStax | CC BY 4.0 (OpenStax, pinned pre-2026 release) | 7 | 167 | 241,289 (18.0%) |
| Wikibooks | CC BY-SA 4.0 (Wikibooks) | 8 | 233 | 100,215 (7.5%) |
| Brown Corpus | Brown Corpus: distributed with permission of the copyright holder, redistribution permitted | 9 | 76 | 69,787 (5.2%) |
| Wikinews | CC BY 2.5 (Wikinews) | 2 | 114 | 65,487 (4.9%) |

## Terms and attribution, by source

- **Project Gutenberg.** The texts are in the public domain in the USA; their status in other countries may differ. The stored passages carry no Project Gutenberg header, licence or trademark text (checked: 0 passages mention it).
- **Wikipedia and Wikibooks** are under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).
  - Authors: the Wikipedia or Wikibooks contributors; each article's history at its URL lists them.
  - Under ShareAlike, these passages and the annotations derived from them in the education estates are offered under CC BY-SA 4.0.
- **OpenStax** is under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
  - The textbooks are taken from pinned pre-2026 releases, with the commit in each URL. OpenStax has since moved its current library to CC BY-NC-SA 4.0. The pinned copies were obtained under CC BY 4.0, and those terms apply to them.
  - Attribution: OpenStax, the book title as listed, and a link to the free version at https://openstax.org.
- **Wikinews** is under CC BY 2.5 (https://creativecommons.org/licenses/by/2.5/). Authors: the Wikinews contributors.
- **The Brown Corpus** (W. N. Francis and H. Kucera, Brown University, 1964; revised 1971 and 1979) comes through the NLTK data distribution. **Its terms are unresolved.**
  - The corpus README in that distribution states: "Distributed with the permission of the copyright holder, redistribution permitted." That is the statement recorded in the estates.
  - The NLTK data index lists the same package as "May be used for non-commercial purposes", and NLTK's dataset licence summary groups it under non-commercial or educational use.
  - The original Brown Corpus manual is stricter still. It asks permission for reproduction beyond short extracts, and it treats the tagged version, the form NLTK distributes, as copyrighted as a whole by Francis and Kucera.
  - **This redistribution has not been confirmed with the rights holders.** The release is designated for non-commercial research and educational use (`NOTICE`), but that designation does not itself establish permission. Rights holders may ask for the material to be amended or withdrawn; contact details are in `NOTICE`.

### Wikipedia (CC BY-SA 4.0)

| Article | Authors | URL |
|---|---|---|
| Ada Lovelace | Wikipedia contributors | https://en.wikipedia.org/wiki/Ada_Lovelace |
| Aesthetics | Wikipedia contributors | https://en.wikipedia.org/wiki/Aesthetics |
| Amazon rainforest | Wikipedia contributors | https://en.wikipedia.org/wiki/Amazon_rainforest |
| Ant | Wikipedia contributors | https://en.wikipedia.org/wiki/Ant |
| Antibiotic | Wikipedia contributors | https://en.wikipedia.org/wiki/Antibiotic |
| Apollo program | Wikipedia contributors | https://en.wikipedia.org/wiki/Apollo_program |
| Big Bang | Wikipedia contributors | https://en.wikipedia.org/wiki/Big_Bang |
| Bird migration | Wikipedia contributors | https://en.wikipedia.org/wiki/Bird_migration |
| Black hole | Wikipedia contributors | https://en.wikipedia.org/wiki/Black_hole |
| Catherine the Great | Wikipedia contributors | https://en.wikipedia.org/wiki/Catherine_the_Great |
| Cell (biology) | Wikipedia contributors | https://en.wikipedia.org/wiki/Cell_(biology) |
| Climate change | Wikipedia contributors | https://en.wikipedia.org/wiki/Climate_change |
| Cold War | Wikipedia contributors | https://en.wikipedia.org/wiki/Cold_War |
| Consciousness | Wikipedia contributors | https://en.wikipedia.org/wiki/Consciousness |
| Coral reef | Wikipedia contributors | https://en.wikipedia.org/wiki/Coral_reef |
| DNA | Wikipedia contributors | https://en.wikipedia.org/wiki/DNA |
| Electricity | Wikipedia contributors | https://en.wikipedia.org/wiki/Electricity |
| Empiricism | Wikipedia contributors | https://en.wikipedia.org/wiki/Empiricism |
| Epistemology | Wikipedia contributors | https://en.wikipedia.org/wiki/Epistemology |
| Ethics | Wikipedia contributors | https://en.wikipedia.org/wiki/Ethics |
| Eucalyptus | Wikipedia contributors | https://en.wikipedia.org/wiki/Eucalyptus |
| Existentialism | Wikipedia contributors | https://en.wikipedia.org/wiki/Existentialism |
| Federation of Australia | Wikipedia contributors | https://en.wikipedia.org/wiki/Federation_of_Australia |
| Fibonacci sequence | Wikipedia contributors | https://en.wikipedia.org/wiki/Fibonacci_sequence |
| Free will | Wikipedia contributors | https://en.wikipedia.org/wiki/Free_will |
| French Revolution | Wikipedia contributors | https://en.wikipedia.org/wiki/French_Revolution |
| Game theory | Wikipedia contributors | https://en.wikipedia.org/wiki/Game_theory |
| Graph theory | Wikipedia contributors | https://en.wikipedia.org/wiki/Graph_theory |
| Great Barrier Reef | Wikipedia contributors | https://en.wikipedia.org/wiki/Great_Barrier_Reef |
| Greenhouse effect | Wikipedia contributors | https://en.wikipedia.org/wiki/Greenhouse_effect |
| History of Australia | Wikipedia contributors | https://en.wikipedia.org/wiki/History_of_Australia |
| Ibn Battuta | Wikipedia contributors | https://en.wikipedia.org/wiki/Ibn_Battuta |
| Immune system | Wikipedia contributors | https://en.wikipedia.org/wiki/Immune_system |
| Industrial Revolution | Wikipedia contributors | https://en.wikipedia.org/wiki/Industrial_Revolution |
| Infinity | Wikipedia contributors | https://en.wikipedia.org/wiki/Infinity |
| Kangaroo | Wikipedia contributors | https://en.wikipedia.org/wiki/Kangaroo |
| Leonardo da Vinci | Wikipedia contributors | https://en.wikipedia.org/wiki/Leonardo_da_Vinci |
| Lichen | Wikipedia contributors | https://en.wikipedia.org/wiki/Lichen |
| Mahatma Gandhi | Wikipedia contributors | https://en.wikipedia.org/wiki/Mahatma_Gandhi |
| Mali Empire | Wikipedia contributors | https://en.wikipedia.org/wiki/Mali_Empire |
| Mangrove | Wikipedia contributors | https://en.wikipedia.org/wiki/Mangrove |
| Marie Curie | Wikipedia contributors | https://en.wikipedia.org/wiki/Marie_Curie |
| Mathematical induction | Wikipedia contributors | https://en.wikipedia.org/wiki/Mathematical_induction |
| Mathematical proof | Wikipedia contributors | https://en.wikipedia.org/wiki/Mathematical_proof |
| Meiji Restoration | Wikipedia contributors | https://en.wikipedia.org/wiki/Meiji_Restoration |
| Metaphysics | Wikipedia contributors | https://en.wikipedia.org/wiki/Metaphysics |
| Ming dynasty | Wikipedia contributors | https://en.wikipedia.org/wiki/Ming_dynasty |
| Monarch butterfly | Wikipedia contributors | https://en.wikipedia.org/wiki/Monarch_butterfly |
| Nelson Mandela | Wikipedia contributors | https://en.wikipedia.org/wiki/Nelson_Mandela |
| Neuron | Wikipedia contributors | https://en.wikipedia.org/wiki/Neuron |
| Octopus | Wikipedia contributors | https://en.wikipedia.org/wiki/Octopus |
| Partition of India | Wikipedia contributors | https://en.wikipedia.org/wiki/Partition_of_India |
| Periodic table | Wikipedia contributors | https://en.wikipedia.org/wiki/Periodic_table |
| Phenomenology (philosophy) | Wikipedia contributors | https://en.wikipedia.org/wiki/Phenomenology_(philosophy) |
| Philosophy of mind | Wikipedia contributors | https://en.wikipedia.org/wiki/Philosophy_of_mind |
| Philosophy of science | Wikipedia contributors | https://en.wikipedia.org/wiki/Philosophy_of_science |
| Photosynthesis | Wikipedia contributors | https://en.wikipedia.org/wiki/Photosynthesis |
| Plate tectonics | Wikipedia contributors | https://en.wikipedia.org/wiki/Plate_tectonics |
| Platypus | Wikipedia contributors | https://en.wikipedia.org/wiki/Platypus |
| Prime number | Wikipedia contributors | https://en.wikipedia.org/wiki/Prime_number |
| Probability | Wikipedia contributors | https://en.wikipedia.org/wiki/Probability |
| Problem of evil | Wikipedia contributors | https://en.wikipedia.org/wiki/Problem_of_evil |
| Pythagorean theorem | Wikipedia contributors | https://en.wikipedia.org/wiki/Pythagorean_theorem |
| Quantum mechanics | Wikipedia contributors | https://en.wikipedia.org/wiki/Quantum_mechanics |
| Rationalism | Wikipedia contributors | https://en.wikipedia.org/wiki/Rationalism |
| Roman Empire | Wikipedia contributors | https://en.wikipedia.org/wiki/Roman_Empire |
| Rosalind Franklin | Wikipedia contributors | https://en.wikipedia.org/wiki/Rosalind_Franklin |
| Semiconductor | Wikipedia contributors | https://en.wikipedia.org/wiki/Semiconductor |
| Simón Bolívar | Wikipedia contributors | https://en.wikipedia.org/wiki/Simón_Bolívar |
| Social contract | Wikipedia contributors | https://en.wikipedia.org/wiki/Social_contract |
| Statistics | Wikipedia contributors | https://en.wikipedia.org/wiki/Statistics |
| Stoicism | Wikipedia contributors | https://en.wikipedia.org/wiki/Stoicism |
| Tardigrade | Wikipedia contributors | https://en.wikipedia.org/wiki/Tardigrade |
| Thermodynamics | Wikipedia contributors | https://en.wikipedia.org/wiki/Thermodynamics |
| Utilitarianism | Wikipedia contributors | https://en.wikipedia.org/wiki/Utilitarianism |
| Vaccine | Wikipedia contributors | https://en.wikipedia.org/wiki/Vaccine |
| Virtue ethics | Wikipedia contributors | https://en.wikipedia.org/wiki/Virtue_ethics |
| Volcano | Wikipedia contributors | https://en.wikipedia.org/wiki/Volcano |
| Western honey bee | Wikipedia contributors | https://en.wikipedia.org/wiki/Western_honey_bee |
| Wolf | Wikipedia contributors | https://en.wikipedia.org/wiki/Wolf |
| World War I | Wikipedia contributors | https://en.wikipedia.org/wiki/World_War_I |

### Wikibooks (CC BY-SA 4.0)

| Book | Authors | URL |
|---|---|---|
| Beekeeping | Wikibooks contributors | https://en.wikibooks.org/wiki/Beekeeping/ |
| Cookbook (sampled recipes) | Wikibooks contributors | https://en.wikibooks.org/wiki/Cookbook:Recipes |
| First Aid | Wikibooks contributors | https://en.wikibooks.org/wiki/First_Aid/ |
| How To Assemble A Desktop PC | Wikibooks contributors | https://en.wikibooks.org/wiki/How_To_Assemble_A_Desktop_PC/ |
| Juggling | Wikibooks contributors | https://en.wikibooks.org/wiki/Juggling/ |
| Knots | Wikibooks contributors | https://en.wikibooks.org/wiki/Knots/ |
| Sewing | Wikibooks contributors | https://en.wikibooks.org/wiki/Sewing/ |
| Woodworking | Wikibooks contributors | https://en.wikibooks.org/wiki/Woodworking/ |

### OpenStax (CC BY 4.0, pinned pre-2026 releases)

Free versions are at https://openstax.org.

| Book | Authors | Source (pinned) |
|---|---|---|
| astronomy | OpenStax | https://github.com/openstax/osbooks-astronomy/tree/0c021fb283a7dccabe09b08f49dacdb5f50a20b5 |
| biology | OpenStax | https://github.com/openstax/osbooks-biology-bundle/tree/6a02bc26a2e72702c1f96c41f2d98026b8127c4f |
| chemistry | OpenStax | https://github.com/openstax/osbooks-chemistry-bundle/tree/ac55ea98e6240f5d18e81b8d975f1acd6c969f65 |
| introductory-statistics | OpenStax | https://github.com/openstax/osbooks-introductory-statistics-bundle/tree/074bd14e349451fbc5461d3da09dfb74056f34ad |
| prealgebra | OpenStax | https://github.com/openstax/osbooks-prealgebra-bundle/tree/c1bbed4b86ff5c80686d339a6ca5e4e48fae2483 |
| psychology | OpenStax | https://github.com/openstax/osbooks-psychology/tree/c1b218bc1552e452c7be4d5da60c52a9ae49af0d |
| university-physics | OpenStax | https://github.com/openstax/osbooks-university-physics-bundle/tree/2bd5135881a577f903a431ab7b5d9c90d9f5bde7 |

### Wikinews (CC BY 2.5)

| Collection | Authors | URL |
|---|---|---|
| Wikinews interviews (sampled) | Wikinews contributors | https://en.wikinews.org/wiki/Category:Interviews |
| Wikinews articles (sampled) | Wikinews contributors | https://en.wikinews.org/wiki/Category:Published |

### Brown Corpus (terms unresolved; see above)

| Category | Authors | Source |
|---|---|---|
| Brown corpus, adventure | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, editorial | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, fiction | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, humor | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, mystery | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, news | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, reviews | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, romance | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |
| Brown corpus, science_fiction | Brown Corpus (Francis and Kucera) | nltk_data/corpora/brown |

### Project Gutenberg (public domain in the USA)

| Title | Author | URL |
|---|---|---|
| The Oregon Trail: Sketches of Prairie and Rocky-Mountain Life | Parkman, Francis, 1823-1893 | https://www.gutenberg.org/cache/epub/1015/pg1015.txt |
| Plays | Glaspell, Susan, 1882?-1948 | https://www.gutenberg.org/cache/epub/10623/pg10623.txt |
| Tess of the d'Urbervilles: A Pure Woman | Hardy, Thomas, 1840-1928 | https://www.gutenberg.org/cache/epub/110/pg110.txt |
| Essays of Schopenhauer | Schopenhauer, Arthur, 1788-1860 | https://www.gutenberg.org/cache/epub/11945/pg11945.txt |
| Treasure Island | Stevenson, Robert Louis, 1850-1894 | https://www.gutenberg.org/cache/epub/120/pg120.txt |
| The Playboy of the Western World: A Comedy in Three Acts | Synge, J. M. (John Millington), 1871-1909 | https://www.gutenberg.org/cache/epub/1240/pg1240.txt |
| The Boy Mechanic, Volume 1: 700 Things for Boys to Do | Windsor, H. H. (Henry Haven), 1859-1924 [Editor] | https://www.gutenberg.org/cache/epub/12655/pg12655.txt |
| The French Revolution: A History | Carlyle, Thomas, 1795-1881 | https://www.gutenberg.org/cache/epub/1301/pg1301.txt |
| Pride and Prejudice | Austen, Jane, 1775-1817 | https://www.gutenberg.org/cache/epub/1342/pg1342.txt |
| Great Expectations | Dickens, Charles, 1812-1870 | https://www.gutenberg.org/cache/epub/1400/pg1400.txt |
| Plutarch's Lives, Volume 1 (of 4) | Plutarch, 46-120? | https://www.gutenberg.org/cache/epub/14033/pg14033.txt |
| The Natural History of Selborne | White, Gilbert, 1720-1793 | https://www.gutenberg.org/cache/epub/1408/pg1408.txt |
| The Chemical History of a Candle | Faraday, Michael, 1791-1867 | https://www.gutenberg.org/cache/epub/14474/pg14474.txt |
| Middlemarch | Eliot, George, 1819-1880 | https://www.gutenberg.org/cache/epub/145/pg145.txt |
| The Republic | Plato, 428? BCE-348? BCE | https://www.gutenberg.org/cache/epub/150/pg150.txt |
| An Investigation of the Laws of Thought On which are founded the mathematical theories of logic and probabilities | Boole, George, 1815-1864 | https://www.gutenberg.org/cache/epub/15114/pg15114.txt |
| A Doll's House | Ibsen, Henrik, 1828-1906 | https://www.gutenberg.org/cache/epub/15492/pg15492.txt |
| The Awakening, and Selected Short Stories | Chopin, Kate, 1850-1904 | https://www.gutenberg.org/cache/epub/160/pg160.txt |
| The Art of Public Speaking | Esenwein, J. Berg (Joseph Berg), 1867-1946 | https://www.gutenberg.org/cache/epub/16317/pg16317.txt |
| The Adventures of Sherlock Holmes | Doyle, Arthur Conan, 1859-1930 | https://www.gutenberg.org/cache/epub/1661/pg1661.txt |
| Lay Sermons, Addresses and Reviews | Huxley, Thomas Henry, 1825-1895 | https://www.gutenberg.org/cache/epub/16729/pg16729.txt |
| Uncle Vanya: Scenes from Country Life in Four Acts | Chekhov, Anton Pavlovich, 1860-1904 | https://www.gutenberg.org/cache/epub/1756/pg1756.txt |
| Public School Domestic Science | Hoodless, Adelaide, 1857-1910 | https://www.gutenberg.org/cache/epub/18097/pg18097.txt |
| Autobiography of Benjamin Franklin | Franklin, Benjamin, 1706-1790 | https://www.gutenberg.org/cache/epub/20203/pg20203.txt |
| Walden, and On The Duty Of Civil Disobedience | Thoreau, Henry David, 1817-1862 | https://www.gutenberg.org/cache/epub/205/pg205.txt |
| Carpentry for Boys In a Simple Language, Including Chapters on Drawing, Laying Out Work, Designing and Architecture With 250 Original Illustrations | Zerbe, James Slough, 1849-1921 | https://www.gutenberg.org/cache/epub/20763/pg20763.txt |
| The call of the wild | London, Jack, 1876-1916 | https://www.gutenberg.org/cache/epub/215/pg215.txt |
| Heart of Darkness | Conrad, Joseph, 1857-1924 | https://www.gutenberg.org/cache/epub/219/pg219.txt |
| Kim | Kipling, Rudyard, 1865-1936 | https://www.gutenberg.org/cache/epub/2226/pg2226.txt |
| Narrative of the Life of Frederick Douglass, an American Slave | Douglass, Frederick, 1818-1895 | https://www.gutenberg.org/cache/epub/23/pg23.txt |
| Up from Slavery: An Autobiography | Washington, Booker T., 1856-1915 | https://www.gutenberg.org/cache/epub/2376/pg2376.txt |
| My Ántonia | Cather, Willa, 1873-1947 | https://www.gutenberg.org/cache/epub/242/pg242.txt |
| The Naturalist on the River Amazons | Bates, Henry Walter, 1825-1892 | https://www.gutenberg.org/cache/epub/2440/pg2440.txt |
| Eminent Victorians | Strachey, Lytton, 1880-1932 | https://www.gutenberg.org/cache/epub/2447/pg2447.txt |
| Moby Dick; Or, The Whale | Melville, Herman, 1819-1891 | https://www.gutenberg.org/cache/epub/2489/pg2489.txt |
| Amateur Gardencraft: A Book for the Home-Maker and Garden Lover | Rexford, Eben E. (Eben Eugene), 1848-1916 | https://www.gutenberg.org/cache/epub/25278/pg25278.txt |
| The Malay Archipelago, Volume 1 The Land of the Orang-utan and the Bird of Paradise; A Narrative of Travel, with Studies of Man and Nature | Wallace, Alfred Russel, 1823-1913 | https://www.gutenberg.org/cache/epub/2530/pg2530.txt |
| Meditations | Marcus Aurelius, Emperor of Rome, 121-180 | https://www.gutenberg.org/cache/epub/2680/pg2680.txt |
| Dubliners | Joyce, James, 1882-1941 | https://www.gutenberg.org/cache/epub/2814/pg2814.txt |
| Symbolic Logic | Carroll, Lewis, 1832-1898 | https://www.gutenberg.org/cache/epub/28696/pg28696.txt |
| Washington Square | James, Henry, 1843-1916 | https://www.gutenberg.org/cache/epub/2870/pg2870.txt |
| Essays — First Series | Emerson, Ralph Waldo, 1803-1882 | https://www.gutenberg.org/cache/epub/2944/pg2944.txt |
| Relativity: The Special and General Theory | Einstein, Albert, 1879-1955 | https://www.gutenberg.org/cache/epub/30155/pg30155.txt |
| Wild Animals I Have Known | Seton, Ernest Thompson, 1860-1946 | https://www.gutenberg.org/cache/epub/3031/pg3031.txt |
| Leviathan | Hobbes, Thomas, 1588-1679 | https://www.gutenberg.org/cache/epub/3207/pg3207.txt |
| My First Summer in the Sierra | Muir, John, 1838-1914 | https://www.gutenberg.org/cache/epub/32540/pg32540.txt |
| The Scarlet Letter | Hawthorne, Nathaniel, 1804-1864 | https://www.gutenberg.org/cache/epub/33/pg33.txt |
| Calculus Made Easy Being a very-simplest introduction to those beautiful methods which are generally called by the terrifying names of the Differential Calculus and the Integral Calculus | Thompson, Silvanus P. (Silvanus Phillips), 1851-1916 | https://www.gutenberg.org/cache/epub/33283/pg33283.txt |
| A Vindication of the Rights of Woman With Strictures on Political and Moral Subjects | Wollstonecraft, Mary, 1759-1797 | https://www.gutenberg.org/cache/epub/3420/pg3420.txt |
| The Admirable Crichton | Barrie, J. M. (James Matthew), 1860-1937 | https://www.gutenberg.org/cache/epub/3490/pg3490.txt |
| On Liberty | Mill, John Stuart, 1806-1873 | https://www.gutenberg.org/cache/epub/34901/pg34901.txt |
| Science and hypothesis | Poincaré, Henri, 1854-1912 | https://www.gutenberg.org/cache/epub/37157/pg37157.txt |
| How We Think | Dewey, John, 1859-1952 | https://www.gutenberg.org/cache/epub/37423/pg37423.txt |
| Ethics | Spinoza, Benedictus de, 1632-1677 | https://www.gutenberg.org/cache/epub/3800/pg3800.txt |
| Pygmalion | Shaw, Bernard, 1856-1950 | https://www.gutenberg.org/cache/epub/3825/pg3825.txt |
| On the study and difficulties of mathematics | De Morgan, Augustus, 1806-1871 | https://www.gutenberg.org/cache/epub/39088/pg39088.txt |
| An Introduction to Mathematics | Whitehead, Alfred North, 1861-1947 | https://www.gutenberg.org/cache/epub/41568/pg41568.txt |
| Introduction to Mathematical Philosophy | Russell, Bertrand, 1872-1970 | https://www.gutenberg.org/cache/epub/41654/pg41654.txt |
| Wake-Robin | Burroughs, John, 1837-1921 | https://www.gutenberg.org/cache/epub/4203/pg4203.txt |
| North and South | Gaskell, Elizabeth Cleghorn, 1810-1865 | https://www.gutenberg.org/cache/epub/4276/pg4276.txt |
| Beyond Good and Evil | Nietzsche, Friedrich Wilhelm, 1844-1900 | https://www.gutenberg.org/cache/epub/4363/pg4363.txt |
| Anne of Green Gables | Montgomery, L. M. (Lucy Maud), 1874-1942 | https://www.gutenberg.org/cache/epub/45/pg45.txt |
| The Life of the Bee | Maeterlinck, Maurice, 1862-1949 | https://www.gutenberg.org/cache/epub/4511/pg4511.txt |
| Insect Adventures | Fabre, Jean-Henri, 1823-1915 | https://www.gutenberg.org/cache/epub/45812/pg45812.txt |
| Three Dialogues Between Hylas and Philonous in Opposition to Sceptics and Atheists | Berkeley, George, 1685-1753 | https://www.gutenberg.org/cache/epub/4724/pg4724.txt |
| Pragmatism: A New Name for Some Old Ways of Thinking | James, William, 1842-1910 | https://www.gutenberg.org/cache/epub/5116/pg5116.txt |
| The Age of Innocence | Wharton, Edith, 1862-1937 | https://www.gutenberg.org/cache/epub/541/pg541.txt |
| Main Street | Lewis, Sinclair, 1885-1951 | https://www.gutenberg.org/cache/epub/543/pg543.txt |
| Canoe and Camp Cookery A Practical Cook Book for Canoeists, Corinthian Sailors and Outers | Seneca (Writer on outdoor life) | https://www.gutenberg.org/cache/epub/55705/pg55705.txt |
| Jacob's Room | Woolf, Virginia, 1882-1941 | https://www.gutenberg.org/cache/epub/5670/pg5670.txt |
| Fundamental Principles of the Metaphysic of Morals | Kant, Immanuel, 1724-1804 | https://www.gutenberg.org/cache/epub/5682/pg5682.txt |
| The Problems of Philosophy | Russell, Bertrand, 1872-1970 | https://www.gutenberg.org/cache/epub/5827/pg5827.txt |
| Beyond the Horizon | O'Neill, Eugene, 1888-1953 | https://www.gutenberg.org/cache/epub/58569/pg58569.txt |
| Personal Memoirs of U. S. Grant, Part 1. | Grant, Ulysses S. (Ulysses Simpson), 1822-1885 | https://www.gutenberg.org/cache/epub/5860/pg5860.txt |
| Discourse on the Method of Rightly Conducting One's Reason and of Seeking Truth in the Sciences | Descartes, René, 1596-1650 | https://www.gutenberg.org/cache/epub/59/pg59.txt |
| History of the Conquest of Mexico; vol. 1/4 | Prescott, William Hickling, 1796-1859 | https://www.gutenberg.org/cache/epub/59755/pg59755.txt |
| Canning, Freezing, Storing Garden Produce | United States. Department of Agriculture | https://www.gutenberg.org/cache/epub/59977/pg59977.txt |
| The Boston cooking-school cook book | Farmer, Fannie Merritt, 1857-1915 | https://www.gutenberg.org/cache/epub/65061/pg65061.txt |
| Practical forging and art smithing | Googerty, Thomas F. (Thomas Francis), 1865-1945 | https://www.gutenberg.org/cache/epub/69488/pg69488.txt |
| History of the Decline and Fall of the Roman Empire — Volume 1 | Gibbon, Edward, 1737-1794 | https://www.gutenberg.org/cache/epub/731/pg731.txt |
| Second Treatise of Government | Locke, John, 1632-1704 | https://www.gutenberg.org/cache/epub/7370/pg7370.txt |
| Adventures of Huckleberry Finn | Twain, Mark, 1835-1910 | https://www.gutenberg.org/cache/epub/76/pg76.txt |
| This Side of Paradise | Fitzgerald, F. Scott (Francis Scott), 1896-1940 | https://www.gutenberg.org/cache/epub/805/pg805.txt |
| The Nicomachean ethics of Aristotle | Aristotle, 385 BCE-323 BCE | https://www.gutenberg.org/cache/epub/8438/pg8438.txt |
| The Importance of Being Earnest: A Trivial Comedy for Serious People | Wilde, Oscar, 1854-1900 | https://www.gutenberg.org/cache/epub/844/pg844.txt |
| The Voyage of the Beagle | Darwin, Charles, 1809-1882 | https://www.gutenberg.org/cache/epub/944/pg944.txt |
| An Enquiry Concerning Human Understanding | Hume, David, 1711-1776 | https://www.gutenberg.org/cache/epub/9662/pg9662.txt |

## Experiential checkpoints

The two checkpoints in `ESTATES/exports` hold text from Lewis Carroll, *Through the Looking-Glass* (1871), from Project Gutenberg eBook #12. It is in the public domain in the USA.

## Trained weights

The neural layer of each generation, including the Arm A generator, was trained on the education training partition. That partition includes CC BY-SA, CC BY and Brown Corpus text.

Whether trained weights are adaptations of their training data is legally unsettled. This record does not resolve it, and no licence beyond the MIT software licence is asserted for the weights.

## Language data (NLTK_DATA)

Only the two packages the classifier uses are bundled: `corpora/wordnet` and `taggers/averaged_perceptron_tagger_eng`.

- **Averaged perceptron tagger** (`averaged_perceptron_tagger_eng`): MIT licence, according to the NLTK data index.
- **WordNet 3.0**: under the following licence, which must appear on all copies:

```
WordNet Release 3.0

This software and database is being provided to you, the LICENSEE, by  
Princeton University under the following license.  By obtaining, using  
and/or copying this software and database, you agree that you have  
read, understood, and will comply with these terms and conditions.:  
  
Permission to use, copy, modify and distribute this software and  
database and its documentation for any purpose and without fee or  
royalty is hereby granted, provided that you agree to comply with  
the following copyright notice and statements, including the disclaimer,  
and that the same appear on ALL copies of the software, database and  
documentation, including modifications that you make for internal  
use or for distribution.  
  
WordNet 3.0 Copyright 2006 by Princeton University.  All rights reserved.  
  
THIS SOFTWARE AND DATABASE IS PROVIDED "AS IS" AND PRINCETON  
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES, EXPRESS OR  
IMPLIED.  BY WAY OF EXAMPLE, BUT NOT LIMITATION, PRINCETON  
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES OF MERCHANT-  
ABILITY OR FITNESS FOR ANY PARTICULAR PURPOSE OR THAT THE USE  
OF THE LICENSED SOFTWARE, DATABASE OR DOCUMENTATION WILL NOT  
INFRINGE ANY THIRD PARTY PATENTS, COPYRIGHTS, TRADEMARKS OR  
OTHER RIGHTS.  
  
The name of Princeton University or Princeton may not be used in  
advertising or publicity pertaining to distribution of the software  
and/or database.  Title to copyright in this software, database and  
any associated documentation shall at all times remain with  
Princeton University and LICENSEE agrees to preserve same.
```
